from unittest import TestCase
from unittest.mock import Mock

from .latency import TRACE, play
from .runtime import Policies


class LatencyTests(TestCase):
    def test_each_level_receives_the_same_trace(self):
        for case, key, total, own in (("time-agent", "agent", 30, 3), ("time-tools", "tools", 16, 2),
                                      ("time-leaf", "disk", 10, 10)):
            policy = Policies(exclusive=Mock(return_value=own))
            self.assertEqual(play(policy, case), (f"span={key} total_ms={total}", f"exclusive_ms={own}"))
            policy.exclusive.assert_called_once_with(TRACE, key)

    def test_impossible_duration(self):
        for value in (True, -1, 17):
            with self.assertRaisesRegex(ValueError, "耗时"):
                play(Policies(exclusive=Mock(return_value=value)), "time-tools")
