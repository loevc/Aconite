import unittest
from unittest.mock import Mock

from .freshness import OLD, Decision, Observation, play
from .runtime import Policies


class FreshnessTests(unittest.TestCase):
    def test_answer_describes_observation_age(self):
        rows = (Observation("probe", "40%", 100, 103),)
        decision = Mock(return_value=Decision("observed", "40%", (7, 10)))
        policy = Policies(sample_window=Mock(return_value=(100, 103)),
                          latest_samples=Mock(return_value=rows), freshness_decision=decision)
        self.assertEqual(play(policy, "age-ok"), ("最近一次观测在 7–10 毫秒前，磁盘用量为 40%。",))
        decision.assert_called_once_with(rows, 110, 10)

    def test_invalid_time_stops_before_answer(self):
        policy = Policies(sample_window=Mock(return_value=None), latest_samples=Mock(),
                          freshness_decision=Mock())
        self.assertEqual(play(policy, "age-invalid"), ("recheck: invalid clock",))
        policy.freshness_decision.assert_not_called()

    def test_recheck_cannot_include_unverified_value(self):
        policy = Policies(sample_window=Mock(return_value=(96, 99)), latest_samples=Mock(),
                          freshness_decision=Mock(return_value=Decision("conflict", "40%")))
        with self.assertRaisesRegex(ValueError, "补查"):
            play(policy, "age-conflict")

    def test_preserves_both_sources_until_selection(self):
        probe = Observation("probe", "40%", 100, 103)
        select = Mock(return_value=(probe,))
        policy = Policies(sample_window=Mock(side_effect=[(100, 103), (92, 96)]),
                          latest_samples=select)
        self.assertEqual(play(policy, "newest-late"), ("probe=40% [100,103]",))
        select.assert_called_once_with((probe, Observation("cache", "100%", 92, 96)))

    def test_bad_clock_prevents_partial_ranking(self):
        policy = Policies(sample_window=Mock(side_effect=[(100, 103), None]), latest_samples=Mock())
        self.assertEqual(play(policy, "newest-invalid"), ("invalid",))
        policy.latest_samples.assert_not_called()

    def test_demo_labels_both_clocks(self):
        lines = play(Policies(), "clock-demo")
        self.assertIn("remote_stamp=190 local_arrival=110", lines[0])
        self.assertEqual(lines[2], "local=91 -> remote=189 -> local=95")

    def test_raw_sample_passed_to_hook(self):
        hook = Mock(return_value=(-3, 2))
        self.assertEqual(play(Policies(sample_window=hook), "clock-tight"), ("local=[-3,2]",))
        hook.assert_called_once_with(OLD)

    def test_clock_discontinuity(self):
        self.assertEqual(play(Policies(sample_window=Mock(return_value=None)), "clock-jump"),
                         ("invalid",))
