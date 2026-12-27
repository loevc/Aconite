import unittest
from unittest.mock import Mock

from .disk_followup import BEFORE, Change, HISTORIES, NOW, OLDER, play
from .runtime import Policies


class FollowupTests(unittest.TestCase):
    def test_scenarios_change_capacity_only(self):
        lines = play(Policies(), "usage-demo")
        self.assertEqual(len(lines), 5)
        self.assertTrue(all(line.endswith("显示 42%") for line in lines[2:]))
        self.assertIn("3000 MiB", lines[-1])

    def test_both_citations_keep_turn_numbers(self):
        policy = Policies(prior_disk=Mock(return_value=BEFORE),
                          used_range=Mock(side_effect=[(995, 1000), (996, 1019)]),
                          usage_change=Mock(return_value=Change("uncertain", -4, 24)))
        lines = play(policy, "usage-overlap")
        self.assertIn("第 2 轮 direct/req-2", lines[1])
        self.assertIn("第 3 轮 direct/req-2", lines[2])
        self.assertIn("方向无法确定", lines[3])
        self.assertEqual([c.args for c in policy.used_range.call_args_list], [(1000, 100), (2400, 42)])
        policy.usage_change.assert_called_once_with((995, 1000), (996, 1019))

    def test_replacement_and_bad_meter_block_numeric_answer(self):
        policy = Policies(prior_disk=Mock(side_effect=[None, BEFORE]),
                          used_range=Mock(side_effect=[(995, 1000), None]), usage_change=Mock())
        self.assertIn("确认卷", play(policy, "usage-replaced")[0])
        policy.used_range.assert_not_called()
        self.assertIn("复查", play(policy, "usage-invalid")[0])
        policy.usage_change.assert_not_called()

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
