import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from experiment.src import pipeline


class PipelineTests(TestCase):
    def test_starts_at_generation_by_default_or_at_requested_stage(self):
        with TemporaryDirectory() as directory:
            output = Path(directory) / "run"
            for extra_args, first_module in (([], "generate"), (["--from", "score"], "score")):
                with self.subTest(first_module=first_module):
                    args = ["pipeline", "--output-dir", str(output), *extra_args]
                    stop = RuntimeError("stop after checking the first stage")
                    with patch.object(sys, "argv", args), patch.object(pipeline.subprocess, "run", side_effect=stop) as run:
                        with self.assertRaisesRegex(RuntimeError, "stop after checking the first stage"):
                            pipeline.main()
                    run.assert_called_once()
                    self.assertEqual(run.call_args.args[0][:3], [
                        sys.executable, "-m", f"experiment.src.{first_module}",
                    ])
