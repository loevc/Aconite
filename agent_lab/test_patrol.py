import unittest
from unittest.mock import Mock

from .patrol import A, B, GENERATIONS, QUEUE, play
from .runtime import Policies


class PatrolTests(unittest.TestCase):
    def test_demo_preserves_duplicate_callbacks(self):
        self.assertEqual(play(Policies(), "timer-demo").count(str(A)), 2)

    def test_dispatch_receives_snapshot(self):
        hook = Mock(return_value=(B, A))
        self.assertEqual(play(Policies(due_timers=hook), "timer-pair"), ("b/2 sample@13", "a/4 review@14"))
        hook.assert_called_once_with(QUEUE, GENERATIONS, 14)
        self.assertIsNot(hook.call_args.args[1], GENERATIONS)

    def test_idle(self):
        self.assertEqual(play(Policies(due_timers=Mock(return_value=())), "timer-early"), ("idle",))
