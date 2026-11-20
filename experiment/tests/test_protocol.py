import json
from pathlib import Path
import unittest


class ProtocolTests(unittest.TestCase):
    def test_smoke_config_matches_frozen_layout(self):
        plan = Path("docs/research/analysis-plan.md").read_text()
        layout = json.loads(plan.split("```json\n", 1)[1].split("```", 1)[0])
        config = json.loads(Path("experiment/configs/smoke.json").read_text())
        self.assertEqual({key: config[key] for key in layout}, layout)
