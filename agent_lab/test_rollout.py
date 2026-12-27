import unittest
from unittest.mock import Mock

from .rollout import Count, LOG, ROSTER, play
from .runtime import Policies


class RolloutTests(unittest.TestCase):
    def test_demo_shows_cross_arm_fallback(self):
        lines = play(Policies(), "trial-demo")
        self.assertIn("b easy assigned=new", lines)
        self.assertIn("b served=old success=True at=10", lines)

    def test_unfiltered_receipts_reach_student(self):
        hook = Mock(return_value={("easy", "new"): Count(0, 2)})
        self.assertEqual(play(Policies(trial_counts=hook), "trial-open"), ("easy/new=0/2",))
        hook.assert_called_once_with(ROSTER, LOG, 9)

    def test_missing_hook_names_lesson(self):
        with self.assertRaisesRegex(ValueError, "193"):
            play(Policies(), "trial-close")
