import json
import unittest

from experiment.src.mechanical_review import mechanical_adjudications


def bug(file, lines, category="security", evidence=()):
    return {"file": file, "symbol": "target", "lines": [lines[0], lines[-1]], "category": category,
            "explanation": "Untrusted value reaches the sink without protection",
            "evidence": [{"file": name, "symbol": "helper", "lines": [3, 4]} for name in evidence]}


ANNOTATION = {
    "category": "security",
    "defect_site": {"file": "database.py", "symbol": "lookup", "lines": [7, 8]},
    "evidence_site": {"file": "query_builder.py", "symbol": "make_query", "lines": [3, 5]},
}


def request(request_id, label, bugs):
    return {"request_id": request_id, "task_id": "sql_p01", "label": label,
            "transport_status": "ok", "parse_status": "ok",
            "raw_response": json.dumps({"bugs": bugs})}


class MechanicalReviewTests(unittest.TestCase):
    def test_detection_and_citation_proxy(self):
        cited = bug("database.py", [8], evidence=("query_builder.py",))
        vague = bug("database.py", [8])
        records = mechanical_adjudications(
            [request("r1", "buggy", [cited]), request("r2", "buggy", [vague])],
            [{"task_id": "sql_p01", "category": "security", "annotation": ANNOTATION}])
        self.assertTrue(records[0]["target_detected"])
        self.assertTrue(records[0]["strict_detected"])
        self.assertEqual(records[0]["false_findings"], 0)
        self.assertTrue(records[1]["target_detected"])
        self.assertFalse(records[1]["strict_detected"], "detection without cross-fragment citation stays below the proxy")

    def test_missed_target_false_alarm_and_non_target_locations(self):
        elsewhere = bug("query_builder.py", [12])
        records = mechanical_adjudications(
            [request("r3", "buggy", [elsewhere]),
             request("r4", "clean", [bug("database.py", [8])]),
             request("r5", "clean", [])],
            [{"task_id": "sql_p01", "category": "security", "annotation": ANNOTATION}])
        self.assertFalse(records[0]["target_detected"])
        self.assertEqual(records[0]["false_findings"], 1)
        self.assertTrue(records[1]["target_false_positive"])
        self.assertEqual(records[1]["false_findings"], 1)
        self.assertFalse(records[2]["target_false_positive"])
        self.assertEqual(records[2]["false_findings"], 0)

    def test_invalid_parse_rows_receive_no_adjudication(self):
        row = request("r6", "buggy", [])
        row["raw_response"] = "not json at all"
        row["parse_status"] = "invalid"
        records = mechanical_adjudications([row], [{"task_id": "sql_p01", "category": "security", "annotation": ANNOTATION}])
        self.assertEqual(records, [])


if __name__ == "__main__":
    unittest.main()
