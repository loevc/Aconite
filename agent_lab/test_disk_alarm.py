import unittest
from unittest.mock import Mock

from .disk_alarm import Alarm, LIMITS, STEADY, Wake, play
from .disk_horizon import GROWING
from .runtime import Policies


class AlarmTests(unittest.TestCase):
    def test_scheduler_sees_updated_alarm_and_original_time(self):
        active = Alarm(True, 0, 12)
        policy = Policies(stable_tail=Mock(return_value=GROWING), used_range=Mock(return_value=(1, 2)),
                          growth_rates=Mock(return_value=(6, 14)), full_horizon=Mock(return_value=STEADY),
                          disk_risk=Mock(return_value="watch"), advance_alarm=Mock(return_value=(active, "none")),
                          next_review=Mock(return_value=Wake(16, "sample")))
        self.assertEqual(play(policy, "wake-watch")[-1], "next=sample at=16")
        policy.next_review.assert_called_once_with(STEADY, 12, 14, LIMITS, "watch", active)
        self.assertEqual(policy.full_horizon.call_args.args[-1], (6, 14))

    def test_failed_fit_can_request_fresh_observation(self):
        policy = Policies(stable_tail=Mock(return_value=GROWING), used_range=Mock(return_value=(1, 2)),
                          growth_rates=Mock(return_value=None), full_horizon=Mock(),
                          disk_risk=Mock(return_value="unknown"), advance_alarm=Mock(return_value=(Alarm(), "none")),
                          next_review=Mock(return_value=Wake(12, "sample")))
        self.assertEqual(play(policy, "wake-spike")[-1], "next=sample at=12")
        policy.full_horizon.assert_not_called()
        policy.disk_risk.assert_called_once_with(None, 12, 12, LIMITS)
        policy.next_review.return_value = Wake(12, "review")
        with self.assertRaisesRegex(ValueError, "推进"):
            play(policy, "wake-spike")

    def test_replay_threads_state_and_retains_sample_time(self):
        opened = Alarm(True, 0, 10)
        first = Alarm(True, 1, 11)
        hook = Mock(side_effect=[(opened, "open"), (opened, "none"), (first, "none"), (first, "none")])
        policy = Policies(disk_risk=Mock(side_effect=["urgent", "urgent", "clear", "clear"]),
                          advance_alarm=hook)
        lines = play(policy, "alarm-repeat")
        self.assertEqual(hook.call_args.args, (first, 11, "clear"))
        self.assertIn("t=12 sample=11", lines[-1])
        self.assertIn("confirmations=1", lines[-1])

    def test_same_sample_can_be_reassessed(self):
        hook = Mock(return_value=(Alarm(), "none"))
        policy = Policies(disk_risk=Mock(side_effect=["watch", "urgent"]), advance_alarm=hook)
        play(policy, "alarm-escalate")
        self.assertEqual([c.args[1:] for c in hook.call_args_list], [(10, "watch"), (10, "urgent")])

    def test_demo_separates_sampling_and_review(self):
        lines = play(Policies(), "risk-demo")
        self.assertIn("sampled=12", lines[0])
        self.assertIn("12,14,18", lines[-1])

    def test_review_receives_relative_forecast(self):
        hook = Mock(return_value="watch")
        self.assertEqual(play(Policies(disk_risk=hook), "risk-possible"), ("t=14 risk=watch",))
        hook.assert_called_once_with(STEADY, 12, 14, LIMITS)

    def test_invalid_level_stops_replay(self):
        with self.assertRaisesRegex(ValueError, "风险等级"):
            play(Policies(disk_risk=Mock(return_value="ok")), "risk-static")
