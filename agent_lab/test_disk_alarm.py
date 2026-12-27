import unittest
from unittest.mock import Mock

from .disk_alarm import LIMITS, STEADY, play
from .runtime import Policies


class AlarmTests(unittest.TestCase):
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
