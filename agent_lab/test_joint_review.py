import unittest
from unittest.mock import Mock

from .joint_review import CASES, STEPS, play
from .runtime import Policies


class ReviewTests(unittest.TestCase):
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
