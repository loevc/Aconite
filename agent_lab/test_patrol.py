import unittest
from unittest.mock import Mock

from .disk_alarm import Alarm, Wake
from .patrol import A, B, GENERATIONS, QUEUE, RECOVERING, Step, play
from .runtime import Policies


class PatrolTests(unittest.TestCase):
    def test_failure_does_not_move_sample_timestamp(self):
        hook = Mock(return_value=Step(Alarm(True, 0, 12), 1, Wake(16, "sample"), "none"))
        lines = play(Policies(missed_sample=hook), "miss-first")
        hook.assert_called_once_with(RECOVERING, 0, 15)
        self.assertIn("last=12 failures=1 next=sample@16", lines[0])

    def test_degraded_is_visible_separately(self):
        hook = Mock(return_value=Step(Alarm(True, 0, 12), 3, Wake(19, "sample"), "degraded"))
        self.assertIn("event=degraded active=True", play(Policies(missed_sample=hook), "miss-third")[0])

    def test_demo_preserves_duplicate_callbacks(self):
        self.assertEqual(play(Policies(), "timer-demo").count(str(A)), 2)

    def test_dispatch_receives_snapshot(self):
        hook = Mock(return_value=(B, A))
        self.assertEqual(play(Policies(due_timers=hook), "timer-pair"), ("b/2 sample@13", "a/4 review@14"))
        hook.assert_called_once_with(QUEUE, GENERATIONS, 14)
        self.assertIsNot(hook.call_args.args[1], GENERATIONS)

    def test_idle(self):
        self.assertEqual(play(Policies(due_timers=Mock(return_value=())), "timer-early"), ("idle",))
