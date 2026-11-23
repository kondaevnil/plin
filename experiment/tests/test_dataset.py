import copy
from pathlib import Path
import tempfile
import unittest

from experiment.src.common import stable_hash, write_json
from experiment.src.generate import generate_tasks
from experiment.src.serialize import layout_valid, serialize_tasks
from experiment.src.validate import analyzer_verified, approved_review, validate_tasks


class DatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = generate_tasks()
        cls.rendered = serialize_tasks(cls.tasks)

    def test_quartets_preserve_source_and_layout(self):
        self.assertEqual(len(self.rendered), 12)
        for task in self.tasks:
            variants = [row for row in self.rendered if row["task_id"] == task["task_id"]]
            for label in ("buggy", "clean"):
                near, far = [row for row in variants if row["label"] == label]
                self.assertEqual(near["source_hash"], far["source_hash"])
                self.assertEqual(set(near["block_order"]), set(far["block_order"]))
            self.assertTrue(all(layout_valid(row) for row in variants))
            self.assertTrue(all(7900 <= row["code_context_tokens"] <= 8200 for row in variants))
            self.assertTrue(all("required_explanation" not in row["context"] for row in variants))

    def test_candidates_reject_missing_scientific_evidence(self):
        records = validate_tasks(self.tasks, self.rendered)
        for record in records:
            self.assertFalse(record["accepted"])
            self.assertFalse(record["checks"]["reference_analyzer"])
            self.assertFalse(record["checks"]["witness_tests"])
            self.assertTrue(record["checks"]["source_and_context_integrity"])
            self.assertEqual(len(record["rendered_hashes"]), 4)

    def test_tampered_context_and_missing_quartet_rejected(self):
        rows = copy.deepcopy(self.rendered)
        rows[0]["context"] += "# unexpected source\n"
        rows.pop()
        results = validate_tasks(self.tasks, rows)
        self.assertFalse(results[0]["checks"]["source_and_context_integrity"])
        self.assertFalse(results[-1]["checks"]["quartet"])

    def test_unimplemented_stages_do_not_relabel_smoke(self):
        with self.assertRaisesRegex(ValueError, "smoke and pilot"):
            generate_tasks({"stage": "main", "task_count": 400})

    def test_independent_review_binds_both_source_hashes(self):
        task = self.tasks[0]
        hashes = {label: stable_hash(sources) for label, sources in task["sources"].items()}
        review = {"task_id": task["task_id"], "source_hashes": hashes, "decision": "approved",
                  "reviewer": "Independent reviewer", "author": "Source author", "evidence_necessary": True,
                  "clean_scoped_review": True, "justification": "Reviewed the defect and repaired source."}
        self.assertEqual(approved_review(task["task_id"], hashes, [review]), review)
        for changes in ({"author": " independent REVIEWER "}, {"source_hashes": {**hashes, "clean": "stale"}},
                        {"justification": " "}, {"evidence_necessary": False}):
            with self.subTest(changes=changes):
                self.assertIsNone(approved_review(task["task_id"], hashes, [{**review, **changes}]))
        self.assertIsNone(approved_review(task["task_id"], hashes, [review, review]))

    def test_pilot_quartets_instantiate_with_witnesses(self):
        from experiment.src.witness import run_witness
        config = {"stage": "pilot", "tasks_per_family": 1, "seed": 42, "target_tokens": 1200}
        tasks = generate_tasks(config)
        self.assertEqual(len(tasks), 6)
        families = {task["family"] for task in tasks}
        self.assertEqual(len(families), 6)
        for task in tasks:
            self.assertTrue(task["task_id"].endswith("_p01"))
            buggy, clean = task["sources"]["buggy"], task["sources"]["clean"]
            self.assertEqual(buggy.keys(), clean.keys())
            differing = [name for name in buggy if buggy[name] != clean[name]]
            self.assertEqual(differing, [task["b_block_id"]])
            results = run_witness(task)
            self.assertTrue(results["passed"], results)

    def test_pylint_artifact_requires_source_binding_and_switch(self):
        task = next(task for task in self.tasks if task["task_id"] == "call_001")
        with tempfile.TemporaryDirectory() as temporary:
            records = []
            for label in ("buggy", "clean"):
                artifact = [{"message-id": "E1121", "path": "consumer.py", "line": 4}] if label == "buggy" else []
                write_json(Path(temporary) / f"{label}.json", artifact)
                records.append({"task_id": task["task_id"], "label": label, "analyzer": "Pylint", "version": "3.3.8", "configuration_hash": "test-config", "environment_hash": "test-env", "command": ["pylint"], "source_hash": stable_hash(task["sources"][label]), "artifact": f"{label}.json", "artifact_hash": stable_hash(artifact), "exit_code": 2 if label == "buggy" else 0})
            self.assertTrue(analyzer_verified(task, records, Path(temporary))[0])
            records[0]["source_hash"] = "stale"
            self.assertFalse(analyzer_verified(task, records, Path(temporary))[0])


if __name__ == "__main__":
    unittest.main()
