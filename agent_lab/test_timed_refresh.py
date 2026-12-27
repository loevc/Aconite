import unittest
from unittest.mock import Mock, call

from .runtime import Policies
from .timed_refresh import ROUTES, play


class TimedRefreshTests(unittest.TestCase):
    def test_demo_includes_report_and_route_contracts(self):
        lines = play(Policies(), "launch-demo")
        self.assertEqual(lines[0], "now=110 report=130 age_limit=10")
        self.assertIn("direct latency=5..7 lag<=1 cost=3 success=90%", lines)

    def test_all_routes_share_the_same_answer_time(self):
        hook = Mock(side_effect=[None, None, (123, 123)])
        lines = play(Policies(launch_window=hook), "launch-strict")
        self.assertEqual(hook.call_args_list, [call(r, 110, 130, 3) for r in ROUTES])
        self.assertEqual(lines, ("mirror=None", "relay=None", "direct=(123, 123)"))
