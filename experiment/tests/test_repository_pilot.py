from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from experiment.src.common import read_json, read_jsonl, stable_hash, write_jsonl
from experiment.src.repository_pilot.evaluation import analyze, findings, review_packet, validate_reviews
from experiment.src.repository_pilot.execution import accounting, execute, inspect_response, load_journals
from experiment.src.repository_pilot.planning import build_plan, load_plan, reference_coverage
from experiment.src.repository_pilot.reference import require_accepted, review_scope, rule_switch


EXPERIMENT = Path(__file__).resolve().parents[1]
FIXTURE = EXPERIMENT / "fixtures/repository_pilot"


class RepositoryPilotTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = read_json(FIXTURE / "manifest.json")
        cls.sources = {row["path"]: (FIXTURE / "tree" / row["path"]).read_bytes().decode()
                       for row in cls.manifest["files"]}
        cls.config = read_json(EXPERIMENT / "configs/repository-pilot-fixture.json")
        cls.prompt = (EXPERIMENT / "prompts/repository_pilot_v1.txt").read_text()
        cls.plan, cls.jobs = build_plan(cls.manifest, cls.sources, cls.config, cls.prompt)
        cls.reference = read_json(FIXTURE / "reference.json")
        cls.fixtures = read_json(FIXTURE / "responses.json")
        cls.validity = read_jsonl(FIXTURE / "validity.jsonl")
        cls.matches = read_jsonl(FIXTURE / "matches.jsonl")

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def run_fixtures(self):
        with patch("experiment.src.repository_pilot.execution.send_request", side_effect=AssertionError("network")):
            execute(self.root, self.plan, self.manifest, self.reference, self.jobs,
                    mode="fixture", fixtures=self.fixtures)
        return load_journals(self.root, self.plan, self.reference, self.manifest, "fixture")

    def test_plan_preserves_exact_inputs_and_keeps_private_reference_out(self):
        conditions = {}
        for row in self.plan["requests"]:
            payload = self.jobs[row["request_id"]]
            conditions.setdefault(row["condition"], []).append(row)
            self.assertEqual(stable_hash(payload), row["payload_hash"])
            self.assertNotIn("FIX-CALL", json.dumps(payload))
            self.assertNotIn("offline-judge", json.dumps(payload))
            for path in row["files"]:
                self.assertIn(self.sources[path], payload["messages"][1]["content"])
        expected = sorted(self.sources)
        for rows in conditions.values():
            self.assertEqual(sorted(path for row in rows for path in row["files"]), expected)
            self.assertEqual(sum(row["output_tokens"] for row in rows), self.config["output_tokens"])
        self.assertEqual(conditions["A"][0]["payload_hash"], conditions["A2"][0]["payload_hash"])
        self.assertNotEqual(conditions["A"][0]["request_id"], conditions["A2"][0]["request_id"])
        self.assertEqual([path for row in sorted(conditions["C"], key=lambda row: row["chunk"])
                          for path in row["files"]], expected)

    def test_modified_frozen_plan_and_oversized_file_are_rejected(self):
        changed = deepcopy(self.plan)
        changed["requests"][0]["input_tokens"] -= 1
        changed["plan_hash"] = stable_hash({key: value for key, value in changed.items() if key != "plan_hash"})
        with self.assertRaisesRegex(ValueError, "does not reproduce"):
            load_plan(changed, self.manifest, self.sources, self.prompt)
        changed = deepcopy(self.plan)
        single_request_pass = next(row for row in changed["requests"] if row["condition"] == "A")
        single_request_pass["chunk"] = False
        with self.assertRaisesRegex(ValueError, "does not reproduce"):
            load_plan(changed, self.manifest, self.sources, self.prompt)
        with self.assertRaisesRegex(ValueError, "whole-file chunk"):
            build_plan(self.manifest, self.sources, {**self.config, "chunk_input_tokens": 200}, self.prompt)
        with self.assertRaisesRegex(ValueError, "model limits"):
            size = {**self.config, "model": {**self.config["model"], "max_input_tokens": 500}}
            build_plan(self.manifest, self.sources, size, self.prompt)

    def test_offline_metrics_and_resume(self):
        histories = self.run_fixtures()
        status_by_condition = {(row["condition"], row["chunk"]): [
            item["status"] for item in histories[row["request_id"]]] for row in self.plan["requests"]}
        self.assertEqual(status_by_condition["B1", 0], ["transport_error", "empty"])
        self.assertEqual(status_by_condition["B2", 0], [])
        self.assertEqual(status_by_condition["A2", 0], ["truncated"])
        self.assertEqual(histories, self.run_fixtures())
        claims = findings(self.manifest, histories)
        packet = review_packet(self.manifest, self.sources, claims)
        self.assertTrue(all("request_id" not in row and "condition" not in row and "model" not in row
                            for row in packet["claims"]))
        coverage = reference_coverage(self.plan, self.manifest, self.reference, fixture=True)
        report = analyze(self.root, self.plan, self.manifest, histories, claims, self.validity,
                         self.matches, coverage, self.reference, "fixture")
        self.assertEqual(report["complete_passes"], ["A", "B1", "C"])
        self.assertEqual(report["incomplete_passes"], ["B2", "A2"])
        metrics = report["conditions"]
        self.assertAlmostEqual(metrics["A"]["precision"]["estimate"], 3 / 5)
        self.assertEqual(metrics["A"]["precision"]["bounds"], [3 / 6, 4 / 6])
        self.assertEqual(metrics["A"]["recall"]["bounds"], [2 / 4, 3 / 4])
        self.assertEqual(metrics["C"]["precision"]["confirmed"], 3)
        self.assertEqual(metrics["C"]["findings"], 4)
        self.assertEqual(metrics["C"]["recall"]["missed"], ["FIX-CALL", "FIX-STATE"])
        self.assertIsNone(metrics["B1"]["precision"]["estimate"])
        paired = report["comparisons"]["A/C"]
        self.assertEqual(paired["both"], ["FIX-STREAM"])
        self.assertEqual(paired["left_only"], ["FIX-CALL"])
        self.assertEqual(paired["right_only"], ["FIX-MEAN"])
        self.assertEqual(paired["unknown"], ["FIX-STATE"])
        self.assertFalse(paired["by_evidence_group"]["unknown"]["available"])
        stale = [{**self.validity[0], "response_hash": "a"}]
        with self.assertRaisesRegex(ValueError, "different source or response"):
            validate_reviews(stale, [], claims, self.reference, "fixture")
        without_targets = {**self.reference, "bugs": []}
        empty = analyze(self.root, self.plan, self.manifest, histories, claims, [], [],
                        [], without_targets, "fixture")
        self.assertIsNone(empty["conditions"]["A"]["recall"]["estimate"])
        self.assertFalse(empty["comparisons"]["A/C"]["available"])

    def test_malformed_or_out_of_chunk_response_is_terminal(self):
        chunk = next(row for row in self.plan["requests"] if (row["condition"], row["chunk"]) == ("C", 2))
        result = next(row["results"][0] for row in self.fixtures if row["condition"] == "A")
        status, kept, rejected = inspect_response(result, chunk, self.manifest)
        self.assertEqual(status, "partial")
        self.assertEqual([index for index, _ in kept], [5])
        self.assertEqual(len(rejected), 5)
        fixtures = deepcopy(self.fixtures)
        row = next(row for row in fixtures if row["condition"] == "B1")
        row["results"].insert(0, {"raw_response": "bad", "finish_reason": "stop"})
        row["results"].pop()
        execute(self.root, self.plan, self.manifest, self.reference, self.jobs, mode="fixture", fixtures=fixtures)
        histories = load_journals(self.root, self.plan, self.reference, self.manifest, "fixture")
        b1 = next(row["request_id"] for row in self.plan["requests"] if row["condition"] == "B1")
        self.assertEqual([row["status"] for row in histories[b1]], ["invalid_format"])

    def test_invalid_citation_preserves_other_findings_in_full_and_chunked_passes(self):
        fixtures = deepcopy(self.fixtures)
        targets = {("A", 0), ("C", 0)}
        for fixture in fixtures:
            if (fixture["condition"], fixture["chunk"]) in targets:
                result = fixture["results"][0]
                valid = next(bug for bug in json.loads(result["raw_response"])["bugs"]
                             if bug["file"] == "src/demo/b_import.py")
                bad_citation = {**valid["evidence"][0], "file": "src/demo/not-in-snapshot.py"}
                result["raw_response"] = json.dumps({"bugs": [{**valid, "evidence": [bad_citation]}, valid]})
                fixture["results"].append({"raw_response": '{"bugs":[]}', "finish_reason": "stop"})

        execute(self.root, self.plan, self.manifest, self.reference, self.jobs, mode="fixture", fixtures=fixtures)
        histories = load_journals(self.root, self.plan, self.reference, self.manifest, "fixture")
        claims = findings(self.manifest, histories)
        matching_ids = []
        for row in self.plan["requests"]:
            if (row["condition"], row["chunk"]) not in targets:
                continue
            attempt, = histories[row["request_id"]]
            self.assertEqual(attempt["status"], "partial")
            self.assertEqual(attempt["rejected_findings"], [{"index": 0, "reason": "invalid_evidence_location"}])
            matching_ids.append(stable_hash([self.plan["corpus_hash"], row["request_id"], attempt["response_hash"], 1]))
        self.assertEqual(sum(finding_id in claims for finding_id in matching_ids), 2)
        validity = []
        matches = []
        for finding_id in matching_ids:
            fields = {key: claims[finding_id][key] for key in ("finding_id", "corpus_hash", "response_hash")}
            provenance = {"kind": "fixture", "reviewer": "fixture judge"}
            verdict = {**fields, "status": "confirmed", "rationale": "Owned file not closed", "provenance": provenance}
            validity.append(verdict)
            matches.append({**fields, "root_id": "stream", "reference_id": "FIX-STREAM", "possible_reference_ids": [],
                            "validity_hash": stable_hash(verdict), "reference_hash": stable_hash(self.reference),
                            "rationale": verdict["rationale"], "provenance": provenance})
        coverage = reference_coverage(self.plan, self.manifest, self.reference, fixture=True)
        report = analyze(self.root, self.plan, self.manifest, histories, claims, validity,
                         matches, coverage, self.reference, "fixture")
        for condition in ("A", "C"):
            result = report["conditions"][condition]
            self.assertFalse(result["complete"])
            self.assertEqual(result["rejected_findings"], 1)
            self.assertEqual(result["recall"]["detected"], ["FIX-STREAM"])
            self.assertIn("FIX-CALL", result["recall"]["unknown"])
        self.assertEqual(report["comparisons"]["A/C"]["both"], ["FIX-STREAM"])

        attempts_path = self.root / "attempts.jsonl"
        legacy_rows = read_jsonl(attempts_path)
        for row in legacy_rows:
            if row["status"] == "partial":
                row["status"] = "invalid_format"
            del row["rejected_findings"]
        write_jsonl(attempts_path, legacy_rows)
        replayed = load_journals(self.root, self.plan, self.reference, self.manifest, "fixture")
        self.assertEqual(replayed, histories)
        execute(self.root, self.plan, self.manifest, self.reference, self.jobs, mode="fixture", fixtures=fixtures)
        self.assertEqual(read_jsonl(attempts_path), legacy_rows)

    def test_live_budget_retry_and_interrupted_intent_with_stub_transport(self):
        external = {"audit": 0.10, "judging": 0.20}
        config = {**self.config, "external_reserves_usd": external}
        plan, jobs = build_plan(self.manifest, self.sources, config, self.prompt)
        dispatched = []
        stop_at = 3

        def transport(model, payload, timeout):
            dispatched.append(stable_hash(payload))
            if len(dispatched) == 1:
                return {"error": "timeout", "retryable": True}
            if len(dispatched) == stop_at:
                raise RuntimeError("simulated crash after send")
            return {"raw_response": '{"bugs":[]}', "finish_reason": "stop",
                    "usage": {"prompt_tokens": 300, "completion_tokens": 30}}

        def run(ceiling):
            return execute(self.root, plan, self.manifest, self.reference, jobs, mode="live",
                           transport=transport, budget=ceiling)

        with patch.dict("os.environ", {"OPENAI_API_KEY": "fixture-test-only"}), patch("time.sleep"):
            with self.assertRaisesRegex(ValueError, "Full comparison requires"):
                run(plan["comparison_reserve_usd"] - 0.01)
            self.assertEqual(dispatched, [])
            with self.assertRaisesRegex(RuntimeError, "simulated crash"):
                run(plan["comparison_reserve_usd"])
            histories = load_journals(self.root, plan, self.reference, self.manifest, "live")
            completed, interrupted, *_ = plan["requests"]
            self.assertEqual(dispatched[:2], [completed["payload_hash"]] * 2)
            self.assertEqual(histories[interrupted["request_id"]][0]["status"], "ambiguous")
            totals = run(plan["comparison_reserve_usd"])
            self.assertAlmostEqual(totals["detector_held_usd"], completed["reserve_usd"] + interrupted["reserve_usd"])
            self.assertEqual(len(dispatched), len(plan["requests"]) + 1)
            self.assertEqual(run(plan["comparison_reserve_usd"]), totals)
            self.assertEqual(len(dispatched), len(plan["requests"]) + 1)
            histories = load_journals(self.root, plan, self.reference, self.manifest, "live")
            receipt = {"request_id": interrupted["request_id"], "attempt": 1, "cost_usd": 0.0, "notes": "stub receipt"}
            reconciled = accounting(self.root, plan, histories, "live", new_receipt=receipt)
            self.assertAlmostEqual(reconciled["detector_held_usd"], completed["reserve_usd"])

    def test_frozen_historical_analyzer_and_independent_review(self):
        directory = EXPERIMENT / "repository-pilot/toolz"
        reference = read_json(directory / "reference.json")
        evidence = read_json(directory / "analyzer.json")
        self.assertTrue(all(rule_switch(evidence, bug) for bug in reference["bugs"]))
        self.assertEqual(stable_hash(evidence), reference["analyzer_evidence_hash"])
        coverage = read_json(directory / "coverage.json")
        self.assertEqual([row["group"] for row in coverage["coverage"]], ["co_located", "co_located"])
        for bug in reference["bugs"]:
            self.assertEqual(bug["review"]["scope_hash"], review_scope(reference["corpus_hash"], bug))

        # Exercise the gate without needing an upstream checkout in the unit suite.
        evidence["snapshot"]["source_hash"] = stable_hash(self.sources)
        evidence["corpus_hash"] = stable_hash(self.manifest)
        reference["corpus_hash"] = evidence["corpus_hash"]
        reference["analyzer_evidence_hash"] = stable_hash(evidence)
        with self.assertRaisesRegex(ValueError, "independently reviewed evidence"):
            require_accepted(reference, evidence, self.manifest, self.sources)

    def test_frozen_luigi_reference_contains_a_real_split_case(self):
        directory = EXPERIMENT / "repository-pilot/luigi"
        manifest = read_json(directory / "manifest.json")
        plan = read_json(directory / "plan.json")
        reference = read_json(directory / "reference.json")
        evidence = read_json(directory / "analyzer.json")
        coverage = {row["id"]: row for row in reference_coverage(plan, manifest, reference)}
        recorded = read_json(directory / "coverage.json")
        self.assertEqual(list(coverage.values()), recorded["coverage"])
        self.assertEqual(reference["analyzer_evidence_hash"], stable_hash(evidence))
        self.assertTrue(all(rule_switch(evidence, bug) for bug in reference["bugs"]))
        scopes = {bug["id"]: review_scope(reference["corpus_hash"], bug) for bug in reference["bugs"]}
        self.assertEqual(scopes, {bug["id"]: bug["review"]["scope_hash"] for bug in reference["bugs"]})
        beam = coverage["LUIGI-BEAM-TASK-INIT"]
        self.assertEqual(beam["group"], "split")
        self.assertEqual({file: position["chunk"] for file, position in beam["positions"]["C"].items()},
                         {"luigi/contrib/beam_dataflow.py": 0, "luigi/__init__.py": 0, "luigi/task.py": 7})
        self.assertEqual(coverage["LUIGI-SALESFORCE-UNICODE"]["group"], "co_located")

if __name__ == "__main__":
    unittest.main()
