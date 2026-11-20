import copy
from pathlib import Path
import tempfile
import unittest

from experiment.src.common import stable_hash, write_json
from experiment.src.generate import generate_tasks
from experiment.src.serialize import layout_valid, serialize_tasks
from experiment.src.validate import analyzer_verified, validate_tasks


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
            self.assertFalse(record["checks"]["independent_review"])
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
        with self.assertRaisesRegex(ValueError, "independently designed templates"):
            generate_tasks({"stage": "pilot", "task_count": 30})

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
