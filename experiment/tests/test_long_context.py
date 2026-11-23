import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import tiktoken

from experiment.src.common import write_json, write_jsonl
from experiment.src.long_context import assemble, block
from experiment.src.long_context_analysis import binomial_limits, paired_change
from experiment.src.long_context_run import Ledger, approved_projects, parse_benchmark_response


class LongContextTests(unittest.TestCase):
    def test_position_moves_one_block_without_changing_source_multiset(self):
        encoder = tiktoken.get_encoding("o200k_base")
        ambient = [block(f"support/module_{i}.py", f"value = {i}\n", encoder) for i in range(18)]
        entry = block("entry.py", "def entry():\n    return compute()\n", encoder)
        evidence = block("logic.py", "def compute():\n    return 1\n", encoder)
        positions = [assemble(ambient, entry, evidence, fraction, encoder) for fraction in (0.15, 0.50, 0.85)]
        self.assertGreater(positions[-1][2] - positions[0][2], 0.6)
        for content, _, _ in positions:
            self.assertEqual(content.replace(evidence["text"], "", 1),
                             entry["text"] + "".join(row["text"] for row in ambient))

    def test_no_discordance_has_non_degenerate_exact_interval(self):
        left = {str(i): True for i in range(30)}
        result = paired_change(left, dict(left))
        self.assertEqual(result["p"], 1)
        self.assertEqual(result["effect"], 0)
        self.assertLess(result["ci95"][0], 0)
        self.assertGreater(result["ci95"][1], 0)
        self.assertAlmostEqual(binomial_limits(0, 30)[1], 1 - 0.025**(1/30), places=10)

    def test_clean_and_buggy_layout_use_the_same_insertion_bound(self):
        encoder = tiktoken.get_encoding("o200k_base")
        ambient = [block(f"support/piece_{i}.py", f"value = {i}\n", encoder) for i in range(8)]
        entry = block("entry.py", "from logic import result\n", encoder)
        small = block("logic.py", "result = 1\n", encoder)
        large = block("logic.py", "result = (1, 2, 3, 4, 5, 6, 7, 8)\n", encoder)
        for fraction in (0.15, 0.50, 0.85):
            a, _, _ = assemble(ambient, entry, small, fraction, encoder, placement_tokens=large["tokens"])
            b, _, _ = assemble(ambient, entry, large, fraction, encoder, placement_tokens=large["tokens"])
            self.assertEqual(a.replace(small["text"], large["text"], 1), b)

    def test_exact_paired_test_omits_unmatched_and_unusable_rows(self):
        left = {str(i): False for i in range(10)} | {"missing": None, "left_only": True}
        right = {str(i): True for i in range(10)} | {"missing": True}
        equally_paired = paired_change(left, right)
        self.assertEqual(equally_paired["complete_pairs"], 10)
        self.assertEqual(equally_paired["effect"], 1)
        self.assertAlmostEqual(equally_paired["p"], 2 / 2**10)

    def test_saved_single_line_response_still_requires_verified_usage(self):
        bug = {"file": "main.py", "symbol": "consume", "lines": [5], "category": "structural_logic",
               "explanation": "The call has an extra argument.", "evidence": []}
        response = {"finish_reason": "stop", "raw_response": json.dumps({"bugs": [bug]}),
                    "usage": {"prompt_tokens": 32768, "completion_tokens_details": {"reasoning_tokens": 0}}}
        self.assertEqual(parse_benchmark_response(response, 32768, 0.03)["bugs"][0]["lines"], [5, 5])
        self.assertIsNone(parse_benchmark_response(response, 65536, 0.03))
        response["usage"]["completion_tokens_details"]["reasoning_tokens"] = 1
        self.assertIsNone(parse_benchmark_response(response, 32768, 0.03))

    def test_admission_rejects_an_entire_unfunded_block(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            write_json(root / "access.json", [{"usage_cost_usd": 0.2}])
            ledger = Ledger(root, {"budget_usd": 1})
            jobs = [{"meta": {"request_id": str(i)}, "reserved_usd": 0.45} for i in range(2)]
            self.assertIsNone(ledger.admit(jobs))
            self.assertFalse(ledger.expected.exists())
            self.assertEqual(ledger.reserved, 0)
            self.assertEqual(ledger.admit(jobs[:1]), jobs[:1])
            self.assertFalse(ledger.admit([]))  # zero outstanding work

    def test_audit_is_bound_to_the_exact_background(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            project = {"release": {"project": "one"}, "content_hash": "exact"}
            review = {"project": "one", "source_hash": "stale", "decision": "approved",
                      "reviewer_type": "automated", "reviewer_model": "review-model", "provider_request_id": "req"}
            write_jsonl(root / "audit-verdicts.jsonl", [review])
            self.assertEqual(approved_projects(root, [project], "review-model"), [])
            write_jsonl(root / "audit-verdicts.jsonl", [dict(review, source_hash="exact")])
            self.assertEqual(approved_projects(root, [project], "review-model"), [project])


if __name__ == "__main__":
    unittest.main()
