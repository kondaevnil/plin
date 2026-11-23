import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from experiment.src.common import read_jsonl, stable_hash, write_json, write_jsonl
from experiment.src.run import parse_response, prepare_jobs, run_experiment, usage_cost


class InferenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.rendered = [{"task_id": "t", "variant_id": "t:" + condition + ":" + label,
                          "condition": condition, "label": label, "template_id": "template", "family": "calls",
                          "category": "structural_logic", "context": "def f():\n    pass\n", "context_hash": stable_hash("def f():\n    pass\n")}
                         for condition in ("near", "far") for label in ("buggy", "clean")]
        self.config = {"seed": 4, "concurrency": 2, "requests_per_minute": 600000, "max_retries": 1,
                       "retry_backoff_seconds": 0.001, "timeout_seconds": 1, "max_cost_usd": 1,
                       "repetitions": 1, "models": [{"model_id": "mock-a", "settings": {"max_tokens": 50},
                       "endpoint": "https://example.invalid/v1/chat/completions", "api_key_env": "EXPERIMENT_TEST_KEY",
                       "verified": True, "verified_at": "2026-11-11", "input_usd_per_million": 1,
                       "output_usd_per_million": 2, "tokenizer": {"encoding": "cl100k_base", "revision": "tiktoken==0.12.0"}}]}
        self.validation = [{"task_id": "t", "accepted": True,
                            "rendered_hashes": {row["variant_id"]: row["context_hash"] for row in self.rendered}}]
        write_jsonl(self.root / "rendered.jsonl", self.rendered)
        write_jsonl(self.root / "validation.jsonl", self.validation)
        write_json(self.root / "models.json", self.config)
        (self.root / "prompt.txt").write_text("Review supplied source. Return JSON.")

    def run_pipeline(self, mode="mock", *, task_ids=None):
        return run_experiment(self.root / "rendered.jsonl", self.root / "validation.jsonl", self.root / "models.json",
                              self.root / "prompt.txt", self.root / "requests.jsonl", mode, task_ids=task_ids)

    def test_mock_resume_and_configuration_binding(self):
        with patch("experiment.src.run.send_request", side_effect=AssertionError("mock must not access network")):
            records = self.run_pipeline()
            self.assertEqual(len(records), 4)
            self.assertEqual(len(self.run_pipeline()), 4)
        expected = read_jsonl(self.root / "requests.jsonl.expected.jsonl")
        self.assertEqual({row["request_id"] for row in expected}, {row["request_id"] for row in records})
        self.assertTrue(all(row["mode"] == "mock" and row["dataset_hash"] for row in expected))
        self.assertTrue(all(row["mode"] == "mock" and row["parse_status"] == "ok" for row in records))
        self.assertEqual({row["cost_estimate"] for row in records}, {0})
        (self.root / "prompt.txt").write_text("Changed prompt")
        with self.assertRaisesRegex(ValueError, "different dataset"):
            self.run_pipeline()

    def test_response_contract_rejects_vague_shapes(self):
        self.assertEqual(parse_response('{"bugs": []}'), {"bugs": []})
        fenced = '```json\n{"bugs": []}\n```'
        self.assertEqual(parse_response(fenced), {"bugs": []}, "one optional code fence is a format accommodation")
        self.assertIsNone(parse_response('```json\n{"bugs": []'), "truncated JSON stays invalid even fenced")
        self.assertIsNone(parse_response('Here are the bugs: {"bugs": []}'), "leading prose stays invalid")
        bug = {"file": "a.py", "symbol": "f", "lines": [1, 2], "category": "security",
               "explanation": "Untrusted input reaches SQL", "evidence": [{"file": "b.py", "symbol": "g", "lines": [3, 4]}]}
        self.assertIsNotNone(parse_response(json.dumps({"bugs": [bug]})))
        for change in ({"category": []}, {"lines": [True, 2]}, {"lines": [0, 2]}, {"explanation": ""}, {"evidence": [None]}):
            self.assertIsNone(parse_response(json.dumps({"bugs": [{**bug, **change}]})))
        spanned = parse_response(json.dumps({"bugs": [{**bug, "lines": [4, 5, 6]}]}))
        self.assertEqual(spanned["bugs"][0]["lines"], [4, 6], "multi-element spans normalize to [start, end]")
        single = parse_response(json.dumps({"bugs": [{**bug, "lines": [5]}]}))
        self.assertEqual(single["bugs"][0]["lines"], [5, 5], "single-line arrays normalize to [line, line]")
        empty = parse_response(json.dumps({"bugs": [{**bug, "lines": []}]}))
        self.assertIsNone(empty, "empty lines stay invalid")

    def test_thinking_setting_is_validated(self):
        self.config["models"][0]["settings"]["thinking"] = {"type": "low"}
        self.assertEqual(len(prepare_jobs(self.rendered, [], self.config, "prompt", "mock")), 4)
        self.config["models"][0]["settings"]["thinking"] = {"type": "on"}
        with self.assertRaisesRegex(ValueError, "thinking"):
            prepare_jobs(self.rendered, [], self.config, "prompt", "mock")

    def test_live_requires_matching_accepted_contexts(self):
        with self.assertRaisesRegex(ValueError, "accepted validation"):
            prepare_jobs(self.rendered, [], self.config, "prompt", "live")
        self.validation[0]["rendered_hashes"][self.rendered[0]["variant_id"]] = "stale"
        with self.assertRaisesRegex(ValueError, "accepted validation"):
            prepare_jobs(self.rendered, self.validation, self.config, "prompt", "live")

    def test_mechanical_validation_cannot_pass_the_independent_review_gate(self):
        self.config["require_independent_source_review"] = True
        with self.assertRaisesRegex(ValueError, "independent source review"):
            prepare_jobs(self.rendered, self.validation, self.config, "prompt", "live")

    def test_automated_source_review_cannot_use_a_test_model(self):
        self.config["automated_source_review_model"] = "mock-a"
        with self.assertRaisesRegex(ValueError, "separate reviewer model"):
            prepare_jobs(self.rendered, self.validation, self.config, "prompt", "live")
        self.config["automated_source_review_model"] = "judge"
        with self.assertRaisesRegex(ValueError, "hash-bound automated"):
            prepare_jobs(self.rendered, self.validation, self.config, "prompt", "live")

    def test_pilot_uses_the_full_manifest_and_resumes_without_replay(self):
        second = [dict(row, task_id="other", variant_id="other" + row["variant_id"][1:]) for row in self.rendered]
        write_jsonl(self.root / "rendered.jsonl", self.rendered + second)
        pilot = self.run_pipeline(task_ids=["t"])
        self.assertEqual(len(pilot), 4)
        manifest_path = self.root / "requests.jsonl.expected.jsonl"
        expected = read_jsonl(manifest_path)
        self.assertEqual(len(expected), 8)
        full = self.run_pipeline()
        self.assertEqual(len(full), 8)
        self.assertEqual(full[:4], pilot)
        self.assertEqual(read_jsonl(manifest_path), expected)

    def test_usage_cost_separates_cache_reads_and_writes(self):
        model = dict(self.config["models"][0], cached_input_usd_per_million=0.1, cache_write_usd_per_million=1.25)
        details = {"cached_tokens": 30, "cache_write_tokens": 10}
        usage = {"prompt_tokens": 100, "completion_tokens": 20, "prompt_tokens_details": details}
        self.assertAlmostEqual(usage_cost(usage, model), (60 + 3 + 12.5 + 40) / 1_000_000)
        details["cache_write_tokens"] = 80
        self.assertIsNone(usage_cost(usage, model))

    def test_live_retries_transport_only_and_reserves_budget(self):
        self.config["concurrency"] = 1
        write_json(self.root / "models.json", self.config)
        fake_encoding = type("Encoding", (), {"encode": lambda self, text: list(text)})()
        with patch.dict("os.environ", {"EXPERIMENT_TEST_KEY": "test-placeholder"}), \
                patch("importlib.metadata.version", return_value="0.12.0"), \
                patch.dict("sys.modules", {"tiktoken": type("Tokenizer", (), {"get_encoding": lambda name: fake_encoding})}):
            responses = [{"error": "HTTP 429", "retryable": True},
                         {"raw_response": "not JSON", "finish_reason": "stop", "usage": {}, "provider_request_id": "p"}]
            responses *= 4

            def respond(*args):
                expected = read_jsonl(self.root / "requests.jsonl.expected.jsonl")
                self.assertEqual(len(expected), 4)
                self.assertTrue(all(row["mode"] == "live" for row in expected))
                return responses.pop(0)

            with patch("experiment.src.run.send_request", side_effect=respond) as send:
                records = self.run_pipeline("live")
                self.assertEqual(len(records), 8)
                self.assertEqual(send.call_count, 8)
                by_request = {}
                for row in records:
                    by_request.setdefault(row["request_id"], []).append(row)
                for attempts in by_request.values():
                    self.assertEqual([row["attempt"] for row in attempts], [1, 2])
                    self.assertEqual(attempts[0]["payload_hash"], attempts[1]["payload_hash"])
                self.assertEqual(sum(row["parse_status"] == "invalid" for row in records), 4)
                self.assertEqual(len(self.run_pipeline("live")), 8)
            (self.root / "requests.jsonl").unlink()
            (self.root / "requests.jsonl.intents.jsonl").unlink()
            (self.root / "requests.jsonl.expected.jsonl").unlink()
            self.config["max_cost_usd"] = 0.000001
            write_json(self.root / "models.json", self.config)
            with patch("experiment.src.run.send_request", side_effect=AssertionError("must reject before network")):
                with self.assertRaisesRegex(ValueError, "worst-case cost"):
                    self.run_pipeline("live")

    def test_interrupted_attempt_blocks_automatic_resumption(self):
        journal = self.root / "requests.jsonl.intents.jsonl"
        with patch("experiment.src.run.parse_response", side_effect=RuntimeError("crash after response")):
            with self.assertRaisesRegex(RuntimeError, "crash after response"):
                self.run_pipeline()
        self.assertTrue(read_jsonl(journal))
        self.assertEqual(len(read_jsonl(self.root / "requests.jsonl.expected.jsonl")), 4)
        self.assertFalse((self.root / "requests.jsonl").exists())
        with patch("experiment.src.run.send_request", side_effect=AssertionError("unresolved request must stop network")):
            with self.assertRaisesRegex(ValueError, "Unresolved in-flight"):
                self.run_pipeline()

    def test_mismatched_expected_manifest_blocks_new_attempts(self):
        path = self.root / "requests.jsonl.expected.jsonl"
        write_jsonl(path, [{"request_id": "different-plan"}])
        with patch("experiment.src.run.send_request", side_effect=AssertionError("manifest must stop network")):
            with self.assertRaisesRegex(ValueError, "manifest belongs"):
                self.run_pipeline()
        self.assertEqual(read_jsonl(path), [{"request_id": "different-plan"}])
        self.assertFalse((self.root / "requests.jsonl.intents.jsonl").exists())


if __name__ == "__main__":
    unittest.main()
