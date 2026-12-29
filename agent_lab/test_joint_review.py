import unittest
from unittest.mock import Mock

from .joint_review import CASES, STEPS, play
from .runtime import Policies


class ReviewTests(unittest.TestCase):
    def test_review_recomputes_before_release(self):
        policy = Policies()
        for step in STEPS:
            setattr(policy, step.hook, Mock(return_value=step.expected))
        policy.bound_congestion.side_effect = [(2, 2, 4, -2), (3, -3, 4, -2)]
        policy.classify_coverage.side_effect = ["mixed", "always"]
        policy.gate_release.side_effect = ["release", "refresh", "deny"]
        self.assertIn("未发送", play(policy, "joint-review-flow")[-1])
        policy.bound_congestion.assert_called_with(((-3, -1),), ((0, 4), (6, 8)), (2, 6))
        calls = policy.gate_release.call_args_list
        self.assertEqual([c.args[1] for c in calls], [7, 8, 8])
        self.assertEqual(calls[1].args[-1] - calls[2].args[-1], {"db"})

    def test_bad_contrast_stops_before_probe(self):
        policy = Policies()
        for step in STEPS:
            setattr(policy, step.hook, Mock(return_value=step.expected))
        policy.verify_contrast.return_value = False
        with self.assertRaisesRegex(ValueError, "LAB-399"):
            play(policy, "joint-review-flow")
        policy.choose_probe_cut.assert_not_called()
        policy.gate_release.assert_not_called()

    def test_independent_workshops(self):
        for step in STEPS:
            with self.subTest(step=step.number):
                policy = Policies()
                self.assertIsNone(getattr(policy, step.hook))
                self.assertEqual(CASES[step.scene], (step.number,))
                self.assertEqual(play(policy, step.scene + "-demo")[0], step.question)
                with self.assertRaisesRegex(ValueError, "需要"):
                    play(policy, step.scene)
                solve = Mock(side_effect=[object(), step.expected])
                setattr(policy, step.hook, solve)
                with self.assertRaisesRegex(ValueError, "复核"):
                    play(policy, step.scene)
                self.assertIn("通过", play(policy, step.scene)[1])
                solve.assert_called_with(*step.inputs)
                self.assertEqual(solve.call_count, 2)
