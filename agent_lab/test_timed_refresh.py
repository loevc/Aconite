import unittest
from unittest.mock import Mock, call

from .freshness import Decision
from .runtime import Policies
from .timed_refresh import ROUTES, Slot, play


class TimedRefreshTests(unittest.TestCase):
    def test_scripted_timeout_and_deadline_receipt(self):
        def script(initial, judge, schedule, fetch):
            judge(initial)
            first, second, last = schedule()
            self.assertIsNone(fetch(first))
            self.assertIsNone(fetch(second))
            sample = fetch(last)
            self.assertEqual((sample.arrived, sample.stamp), (130, 128))
            return judge((*initial, sample))

        slots = (Slot("direct", 116), Slot("mirror", 124), Slot("relay", 126))
        decide = Mock(side_effect=[Decision("expired"), Decision("observed", "42%", (2, 2))])
        policy = Policies(timed_report=script, launch_window=Mock(return_value=(110, 126)),
                          fallback_plan=Mock(return_value=slots), sample_window=Mock(return_value=(1, 2)),
                          latest_samples=Mock(return_value=()), freshness_decision=decide)
        self.assertEqual(play(policy, "timed-last"), (
            "at 130: expired", "direct 116..123 timeout balance=3",
            "mirror 124..126 timeout balance=2", "relay 126..130 ok balance=0",
            "at 130: observed", "disk=42% age=[2,2]"))
        self.assertEqual(decide.call_args_list, [call((), 130, 10)] * 2)

    def test_cannot_fetch_before_planning(self):
        policy = Policies(timed_report=lambda a, b, c, fetch: fetch(Slot("relay", 126)))
        with self.assertRaisesRegex(ValueError, "调用顺序"):
            play(policy, "timed-last")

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
