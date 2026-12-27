import unittest
from unittest.mock import Mock

from .disk_horizon import Band, GROWING, Horizon, SERIES, play
from .runtime import Policies


class HorizonTests(unittest.TestCase):
    def test_demo_changes_capacity_not_percent(self):
        lines = play(Policies(), "full-demo")
        self.assertEqual([line.count("42%") for line in lines[1:]], [3, 3])
        self.assertIn("capacity=100 MiB", lines[1])
        self.assertIn("capacity=1000 MiB", lines[2])

    def test_no_forecast_when_model_does_not_fit(self):
        policy = Policies(stable_tail=Mock(return_value=GROWING), used_range=Mock(return_value=(1, 2)),
                          growth_rates=Mock(return_value=None), full_horizon=Mock())
        self.assertIn("无法估算", play(policy, "full-spike")[-1])
        policy.full_horizon.assert_not_called()

    def test_answer_distinguishes_uncertain_and_already_full(self):
        for span, phrase in ((Horizon(None, None), "不会写满"), (Horizon(0, 0), "已满"),
                             (Horizon(0, None), "无法给出有限"), (Horizon(42, 98), "42 至第 98")):
            policy = Policies(stable_tail=Mock(return_value=GROWING),
                              used_range=Mock(return_value=(1, 2)), growth_rates=Mock(return_value=(0, 1)),
                              full_horizon=Mock(return_value=span))
            lines = play(policy, "full-steady")
            self.assertIn("假设容量不变", lines[1])
            self.assertIn(phrase, lines[-1])
            self.assertEqual(policy.full_horizon.call_args.args[0], 1000)

    def test_fit_keeps_real_minutes_and_intervals(self):
        hook = Mock(return_value=(6, 14))
        policy = Policies(stable_tail=Mock(return_value=GROWING), growth_rates=hook,
                          used_range=Mock(side_effect=[(395, 404), (405, 414), (415, 424)]))
        self.assertEqual(play(policy, "rate-steady")[-1], "rate=[6,14] MiB/min")
        hook.assert_called_once_with((Band(10, 395, 404), Band(11, 405, 414), Band(12, 415, 424)))

    def test_fit_stops_on_insufficient_or_invalid_input(self):
        policy = Policies(stable_tail=Mock(side_effect=[GROWING[1:], GROWING]),
                          used_range=Mock(return_value=None), growth_rates=Mock())
        self.assertIn("不足", play(policy, "rate-short")[0])
        policy.used_range.assert_not_called()
        self.assertIn("不相容", play(policy, "rate-invalid")[0])
        policy.growth_rates.assert_not_called()

    def test_demo_marks_cleanup_before_second_measurement(self):
        lines = play(Policies(), "tail-demo")
        self.assertIn("reset=True", lines[1])
        self.assertIn("reset=False", lines[2])

    def test_gap_is_preserved_for_policy(self):
        hook = Mock(return_value=GROWING[1:])
        self.assertEqual(play(Policies(stable_tail=hook), "tail-gap"), ("minutes=11,12",))
        hook.assert_called_once_with(SERIES["tail-gap"], 2)
