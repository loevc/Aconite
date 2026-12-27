import unittest
from unittest.mock import Mock

from .disk_followup import HISTORIES, NOW, OLDER, play
from .runtime import Policies


class FollowupTests(unittest.TestCase):
    def test_capacity_and_percent_are_distinct(self):
        hook = Mock(return_value=(415, 424))
        self.assertEqual(play(Policies(used_range=hook), "meter-current"), ("used=[415,424] MiB",))
        hook.assert_called_once_with(1000, 42)

    def test_unrepresentable_reading(self):
        policy = Policies(used_range=Mock(return_value=None))
        self.assertEqual(play(policy, "meter-small"), ("impossible",))

    def test_demo_shows_mount_reuse(self):
        lines = play(Policies(), "prior-demo")
        self.assertIn("/data vol-b", lines[-2])
        self.assertIn("/data vol-a", lines[-1])

    def test_history_reaches_hook_unfiltered(self):
        hook = Mock(return_value=OLDER)
        self.assertEqual(play(Policies(prior_disk=hook), "prior-draft"), ("turn=1 75%",))
        hook.assert_called_once_with(NOW, HISTORIES["prior-draft"])

    def test_no_baseline_does_not_expose_other_turns(self):
        policy = Policies(prior_disk=Mock(return_value=None))
        self.assertEqual(play(policy, "prior-remount"), ("no baseline",))
