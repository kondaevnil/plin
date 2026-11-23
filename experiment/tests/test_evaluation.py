import unittest
import random

from experiment.src.analyze import adjust_paired_tests, analyze, paired
from experiment.src.compare_replication import cluster_contrast
from experiment.src.report import render_report
from experiment.src.score import score_requests


def request(task="t1", condition="near", label="buggy", mode="live", model="m1"):
    return {"request_id": f"{task}:{condition}:{label}:{mode}:{model}", "task_id": task,
            "variant_id": f"{task}:{condition}:{label}", "condition": condition, "label": label,
            "mode": mode, "model_id": model, "repetition": 0, "template_id": "template1",
            "family": "wrong_arguments", "attempt": 1, "transport_status": "ok", "parse_status": "ok",
            "raw_response": '{"bugs": []}', "cost_estimate": 0.01, "latency_seconds": 0.25}


def review(row, detected=True, strict=True, fp=False, reviewer="r1"):
    return {"request_id": row["request_id"], "reviewer": reviewer, "target_detected": detected,
            "strict_detected": strict, "target_false_positive": fp, "evidence_cited": strict,
            "valid_unrelated_findings": 0, "false_findings": int(fp), "notes": "manually reviewed"}


class EvaluationTests(unittest.TestCase):
    def test_cross_run_sign_flips_use_families_and_drop_unmatched_tasks(self):
        current = {("calls", "a"): 1, ("resource", "b"): 1, ("other", "c"): -1}
        baseline = {("calls", "a"): 0, ("resource", "b"): 0}
        result = cluster_contrast(current, baseline, 20, random.Random(42))
        self.assertEqual(result["complete_tasks_by_family"], {"calls": 1, "resource": 1})
        self.assertEqual(result["effect"], 1)
        self.assertEqual(result["bootstrap_95_ci"], [1, 1])
        self.assertEqual(result["permutation_p"], 0.5)

    def test_holm_accounts_for_planned_tests_without_pooling_modes(self):
        def group(mode, probabilities):
            return {"mode": mode, "comparisons": {index: {"mcnemar_exact_p_exploratory": p}
                                                for index, p in enumerate(probabilities)}}

        live = group("live", [0.04, 0.01, 0.015, None])
        mock = group("mock", [0.001])
        adjust_paired_tests([live, mock])
        self.assertEqual([item["holm_adjusted_p"] for item in live["comparisons"].values()],
                         [0.08, 0.04, 0.045, None])
        self.assertEqual([item["significant_at_0_05"] for item in live["comparisons"].values()],
                         [False, True, True, None])
        self.assertEqual(mock["comparisons"][0]["holm_adjusted_p"], 0.001)

    def test_per_family_analysis_keeps_task_pairs_in_their_cells(self):
        near = request()
        far = request(condition="far")
        other = dict(request("t2"), family="another_family")
        rows = [near, far, other]
        responses = score_requests(rows, [review(row) for row in rows])
        result = analyze(responses, bootstrap=8, by_family=True)
        groups = {group["family"]: group for group in result["groups"]}
        self.assertEqual(groups["wrong_arguments"]["comparisons"]["strict"]["complete_pairs"], 1)
        self.assertEqual(groups["another_family"]["comparisons"]["strict"]["complete_pairs"], 0)
        self.assertEqual(groups["wrong_arguments"]["comparisons"]["strict"]["hierarchical_bootstrap_95_ci"], [0, 0])

    def test_pending_is_unavailable_and_report_regenerates(self):
        rows = score_requests([request()], [])
        result = analyze(rows, bootstrap=5)
        group = result["groups"][0]
        self.assertIsNone(group["conditions"]["near"]["strict_recall"])
        self.assertEqual(group["comparisons"]["strict"]["complete_pairs"], 0)
        self.assertEqual(group["comparisons"]["strict"]["missing_outcome_delta_bounds"], [-1, 1])
        self.assertIn("pending", render_report(result))
        self.assertEqual(render_report(result), render_report(analyze(rows, bootstrap=5)))

    def test_strict_requires_ordinary_and_reviews_are_typed(self):
        row = request()
        with self.assertRaisesRegex(ValueError, "Strict"):
            score_requests([row], [review(row, detected=False, strict=True)])
        annotation = review(row)
        annotation["false_findings"] = False
        with self.assertRaisesRegex(ValueError, "field"):
            score_requests([row], [annotation])

    def test_disagreement_requires_explicit_adjudication(self):
        row = request()
        annotations = [review(row), review(row, False, False, reviewer="r2")]
        scored = score_requests([row], annotations)[0]
        self.assertEqual(scored["review_status"], "disagreement")
        self.assertIsNone(scored["strict_detected"])
        annotations.append(dict(review(row, reviewer="r3"), adjudicator=True))
        scored = score_requests([row], annotations)[0]
        self.assertTrue(scored["strict_detected"])
        self.assertTrue(scored["review_disagreement"])
        self.assertTrue(scored["adjudicated"])

    def test_transport_retries_are_one_outcome_and_cost_all_attempts(self):
        row = request()
        failed = dict(row, transport_status="error", parse_status="not_attempted")
        success = dict(row, attempt=2)
        scored = score_requests([failed, success], [review(row)])[0]
        self.assertEqual(scored["attempt_count"], 2)
        self.assertEqual(scored["attempt_cost"], 0.02)
        self.assertEqual(scored["attempt_latency_seconds"], 0.5)
        self.assertTrue(scored["outcome_usable"])
        with self.assertRaisesRegex(ValueError, "Multiple completed"):
            score_requests([row, success], [])

    def test_exact_pairs_missing_bounds_and_invalid_exclusion(self):
        requests = []
        annotations = []
        for task in ("t1", "t2", "t3"):
            for condition in ("near", "far"):
                row = request(task, condition)
                requests.append(row)
                annotations.append(review(row, condition == "near", condition == "near"))
        rows = score_requests(requests, annotations)
        result = paired(rows, "buggy", "strict_detected")
        self.assertEqual(result["near_only"], 3)
        self.assertEqual(result["mcnemar_exact_p_exploratory"], 0.25)
        self.assertEqual(result["delta_far_minus_near"], -1)
        rows[0]["outcome_usable"] = False
        result = paired(rows, "buggy", "strict_detected")
        self.assertEqual(result["complete_pairs"], 2)
        self.assertEqual(result["missing_outcome_delta_bounds"], [-1, -2 / 3])

    def test_mock_live_and_repetitions_are_not_pooled(self):
        inputs = [request(mode=mode) for mode in ("mock", "live")]
        inputs.append(dict(request(model="m2"), repetition=1))
        result = analyze(score_requests(inputs, []), bootstrap=5)
        self.assertEqual(len(result["groups"]), 3)
        self.assertIn("MOCK", render_report(result))

    def test_clean_false_alarms_and_issue_metrics_are_distinct(self):
        buggy, clean = request(), request(label="clean")
        scored = score_requests([buggy, clean], [review(buggy), review(clean, False, False, fp=True)])
        group = analyze(scored, bootstrap=5)["groups"][0]
        metrics = group["conditions"]["near"]
        self.assertEqual(metrics["ordinary_recall"], 1)
        self.assertEqual(metrics["strict_recall"], 1)
        self.assertEqual(metrics["target_fpr"], 1)
        self.assertEqual(metrics["target_presence_accuracy"], 0.5)
        self.assertEqual(metrics["issue_precision"], 0.5)
        self.assertIsNone(metrics["issue_f1"])

    def test_expected_manifest_preserves_unattempted_requests(self):
        expected = request(condition="far")
        row = score_requests([], [], [expected])[0]
        self.assertEqual(row["transport_status"], "missing")
        self.assertFalse(row["outcome_usable"])

    def test_quartet_exclusion_propagates_across_models(self):
        inputs = [request(condition=condition, model=model) for model in ("m1", "m2") for condition in ("near", "far")]
        annotations = [review(row) for row in inputs]
        annotations[0].update(exclude_quartet=True, exclusion_reason="unintended additional defect")
        rows = score_requests(inputs, annotations)
        self.assertTrue(all(row["quartet_excluded"] for row in rows))
        self.assertTrue(all(not row["outcome_usable"] for row in rows))
        for group in analyze(rows, bootstrap=5)["groups"]:
            self.assertEqual(group["excluded_tasks"], 1)
            self.assertEqual(group["comparisons"]["strict"]["expected_pairs"], 0)
            self.assertEqual(group["known_estimated_cost"], 0.02)

    def test_versions_do_not_pool_and_exclusions_respect_versions(self):
        first, second = dict(request(), dataset_hash="d1"), dict(request(model="m2"), dataset_hash="d2")
        annotation = dict(review(first), exclude_quartet=True, exclusion_reason="bad source")
        rows = score_requests([first, second], [annotation])
        by_id = {row["request_id"]: row for row in rows}
        self.assertTrue(by_id[first["request_id"]]["quartet_excluded"])
        self.assertFalse(by_id[second["request_id"]]["quartet_excluded"])
        with self.assertRaisesRegex(ValueError, "one dataset"):
            analyze(rows, bootstrap=0)

    def test_unknown_cost_is_not_zero_and_duplicate_review_is_rejected(self):
        row = dict(request(), cost_estimate=None)
        scored = score_requests([row], [])
        group = analyze(scored, bootstrap=0)["groups"][0]
        self.assertIsNone(group["estimated_cost"])
        self.assertEqual(group["unknown_cost_attempts"], 1)
        with self.assertRaisesRegex(ValueError, "Duplicate review"):
            score_requests([row], [review(row), review(row)])


if __name__ == "__main__":
    unittest.main()
