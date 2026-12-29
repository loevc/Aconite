import unittest
from fractions import Fraction
from unittest.mock import Mock

from .runtime import Policies
from .trace_sampling import order_samples, play


class SamplingTests(unittest.TestCase):
    def test_demo_without_student_policy(self):
        self.assertIn("1/8", play(Policies(), "sampling-demo")[0])
        with self.assertRaisesRegex(ValueError, "LAB-405"):
            play(Policies(), "sampling-tail")

    def test_replay_delivers_duplicates_to_student(self):
        solve = Mock(return_value=Fraction(1, 5))
        policy = Policies(estimate_slow_share=solve)
        rows = order_samples()
        self.assertIn("1/5", play(policy, "sampling-tail")[-1])
        solve.assert_called_once_with(rows)
        self.assertIn("5 条", play(policy, "sampling-replay")[0])
        solve.assert_called_with((*rows, rows[0], rows[0]))

    def test_raw_sample_share_is_not_an_estimate(self):
        policy = Policies(estimate_slow_share=Mock(return_value=Fraction(2, 3)))
        with self.assertRaisesRegex(ValueError, "加权分母"):
            play(policy, "sampling-tail")
