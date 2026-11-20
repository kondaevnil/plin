import unittest

from experiment.src.research_analysis import summarize


class RepeatAnalysisTests(unittest.TestCase):
    def test_rates_use_human_reviewed_repeats_and_same_task(self):
        rows = []
        for task in ("a", "b"):
            for model in ("small", "large"):
                for point, labels in (("near", [True, False]), ("far", [False, None])):
                    for label in labels:
                        rows.append({
                            "mode": "live", "run_hash": "run", "dataset_hash": "dataset",
                            "task_id": task, "model_id": model, "condition": point,
                            "label": "buggy", "strict_detected": label, "target_detected": label,
                            "outcome_usable": True, "review_status": "reviewed" if label is not None else "pending",
                            "independent_review_count": 2 if label is not None else 0,
                            "known_attempt_cost": 0.01, "unknown_cost_attempts": 0, "attempt_count": 1,
                            "transport_status": "ok", "parse_status": "ok",
                        })
        result = summarize(rows)
        detection = result["endpoints"]["detection"]
        self.assertEqual(detection["complete_tasks"], 2)
        self.assertEqual(detection["contrast"], -0.5)
        self.assertEqual(detection["missing_bounds"], [-0.5, 0.0])
        self.assertEqual(result["endpoints"]["false_positive"]["complete_tasks"], 0)
        self.assertNotIn("contrast", summarize(rows, variance_only=True)["endpoints"]["detection"])
