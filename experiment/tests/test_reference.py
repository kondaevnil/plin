from pathlib import Path
import tempfile
import unittest

from experiment.src.common import read_json
from experiment.src.reference import reproduce_pylint
from experiment.src.validate import analyzer_verified


class ReferenceTests(unittest.TestCase):
    def test_real_cross_module_pylint_finding_switches(self):
        task = next(task for task in read_json(Path("experiment/templates/smoke.json")) if task["task_id"] == "call_001")
        with tempfile.TemporaryDirectory() as directory:
            records = reproduce_pylint([task], directory)
            verified, details = analyzer_verified(task, records, Path(directory))
            self.assertTrue(verified, details)
            self.assertEqual(details["buggy"]["findings"], [{"rule": "E1121", "file": "consumer.py", "line": 4}])
            self.assertEqual(details["clean"]["findings"], [])
            records[0]["source_hash"] = "stale"
            self.assertFalse(analyzer_verified(task, records, Path(directory))[0])


if __name__ == "__main__":
    unittest.main()
