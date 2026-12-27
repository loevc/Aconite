import unittest
from unittest.mock import Mock

from .freshness import OLD, Observation, play
from .runtime import Policies


class FreshnessTests(unittest.TestCase):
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
