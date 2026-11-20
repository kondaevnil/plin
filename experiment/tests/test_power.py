import unittest

import numpy as np

from experiment.src.power import interval, simulate


class PowerTests(unittest.TestCase):
    def test_interval_uses_tasks(self):
        np.testing.assert_allclose(interval([0.1, 0.1, 0.1]), (0.1, 0.1))
        with self.assertRaises(ValueError):
            interval([0.1])

    def test_more_tasks_narrow_intervals_and_improve_power(self):
        small = simulate(12, 3, 2, 0.55, -0.1, 0.10, 0.15, 4000, np.random.default_rng(42))
        large = simulate(180, 3, 2, 0.55, -0.1, 0.10, 0.15, 4000, np.random.default_rng(42))
        self.assertGreater(large["rejection_rate"], 0.8)
        self.assertLess(small["rejection_rate"], large["rejection_rate"])
        self.assertLess(large["mean_ci_width"], small["mean_ci_width"])

    def test_invalid_support_is_not_clipped(self):
        with self.assertRaises(ValueError):
            simulate(30, 5, 2, 0.9, 0.10, 0.20, 0.15, 100, np.random.default_rng(1))
