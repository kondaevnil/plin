from pathlib import Path
import tempfile
import unittest

from experiment.src.common import read_json
from experiment.src.reference import reproduce_analyzers, reproduce_pylint
from experiment.src.validate import analyzer_verified


CODEQL_CONFIG = Path("experiment/configs/codeql.json")


def codeql_configured():
    if not CODEQL_CONFIG.exists():
        return False
    config = read_json(CODEQL_CONFIG)
    return Path(config["cli_path"]).exists()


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

    @unittest.skipUnless(codeql_configured(), "CodeQL CLI is not configured")
    def test_real_codeql_sql_injection_switches(self):
        task = next(task for task in read_json(Path("experiment/templates/smoke.json")) if task["task_id"] == "sql_001")
        with tempfile.TemporaryDirectory() as directory:
            records = reproduce_analyzers([task], directory, read_json(CODEQL_CONFIG))
            self.assertEqual(len(records), 2)
            verified, details = analyzer_verified(task, records, Path(directory))
            self.assertTrue(verified, details)
            self.assertEqual(details["buggy"]["findings"], [{"rule": "py/sql-injection", "file": "database.py", "line": 8}])
            self.assertEqual(details["clean"]["findings"], [])
            records[0]["source_hash"] = "stale"
            self.assertFalse(analyzer_verified(task, records, Path(directory))[0])


if __name__ == "__main__":
    unittest.main()
