import unittest
from unittest.mock import Mock, call

from .runtime import Policies
from .timed_refresh import ROUTES, Slot, play


class TimedRefreshTests(unittest.TestCase):
    def test_budget_and_bounds_pass_to_planner(self):
        planner = Mock(return_value=(Slot("direct", 116),))
        policy = Policies(launch_window=Mock(return_value=(116, 123)), fallback_plan=planner)
        self.assertEqual(play(policy, "fallback-save"), ("direct@116",))
        planner.assert_called_once_with(ROUTES, {r.name: (116, 123) for r in ROUTES}, 3)

    def test_overlap_duplicate_and_overdraft_are_rejected(self):
        for slots in ((Slot("relay", 120), Slot("mirror", 123)),
                      (Slot("mirror", 120), Slot("mirror", 122)),
                      (Slot("direct", 116), Slot("mirror", 124))):
            policy = Policies(launch_window=Mock(return_value=(110, 128)),
                              fallback_plan=Mock(return_value=slots))
            with self.assertRaises(ValueError):
                play(policy, "fallback-save")

    def test_demo_includes_report_and_route_contracts(self):
        lines = play(Policies(), "launch-demo")
        self.assertEqual(lines[0], "now=110 report=130 age_limit=10")
        self.assertIn("direct latency=5..7 lag<=1 cost=3 success=90%", lines)

    def test_all_routes_share_the_same_answer_time(self):
        hook = Mock(side_effect=[None, None, (123, 123)])
        lines = play(Policies(launch_window=hook), "launch-strict")
        self.assertEqual(hook.call_args_list, [call(r, 110, 130, 3) for r in ROUTES])
        self.assertEqual(lines, ("mirror=None", "relay=None", "direct=(123, 123)"))
