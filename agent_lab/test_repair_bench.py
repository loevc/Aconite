import unittest
from unittest.mock import Mock

from .repair_bench import BASE, NEXT, RUNS, play
from .runtime import Policies


class BenchTests(unittest.TestCase):
    def test_demo_keeps_both_streams_in_original_order(self):
        lines = play(Policies(), "trials-demo")
        self.assertEqual(len(lines), 8)
        self.assertTrue(lines[0].startswith("base b/1"))
        self.assertTrue(lines[4].startswith("next c/1"))

    def test_pass_duplicates_to_student_policy(self):
        hook = Mock(return_value=((BASE[0], NEXT[2]),))
        lines = play(Policies(pair_trials=hook), "trials-repeat")
        hook.assert_called_once_with(*RUNS["trials-repeat"])
        self.assertEqual(lines, ("b/1 published=False->False calls=1->2",))
