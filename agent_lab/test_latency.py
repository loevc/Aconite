from unittest import TestCase
from unittest.mock import Mock

from .latency import FLOW, TRACE, play
from .runtime import Policies


class LatencyTests(TestCase):
    def test_each_configuration_recomputes_its_own_path(self):
        disk = ("plan", "disk-wait", "disk", "report")
        logs = ("plan", "log-wait", "logs", "report")

        def compare(options, budget, measure):
            self.assertEqual(budget, 4)
            self.assertEqual(measure(()), 27)
            self.assertEqual(measure(("logs",)), 27)
            self.assertEqual(measure(("disk-wait",)), 24)
            self.assertEqual(measure(("logs", "disk-wait")), 22)
            return ("logs", "disk-wait")

        policy = Policies(critical=Mock(side_effect=[disk, disk, logs, disk]), optimize=compare)
        trace = play(policy, "tune-four")
        self.assertEqual(trace[1], "before_ms=27 after_ms=22")
        self.assertEqual(policy.critical.call_count, 4)
        self.assertEqual([t.ms for t in policy.critical.call_args.args[0]], [5, 2, 7, 1, 10, 6])
        self.assertEqual([t.ms for t in FLOW], [5, 2, 11, 6, 10, 6])

    def test_no_overbudget_measurements(self):
        for keys in (("report",), ("logs", "logs"), ("missing",), ("disk-wait", "logs")):
            policy = Policies(critical=Mock(return_value=("plan", "disk-wait", "disk", "report")),
                              optimize=Mock(return_value=keys))
            with self.assertRaisesRegex(ValueError, "优化"):
                play(policy, "tune-two")
            policy.critical.assert_called_once()

    def test_report_path_includes_waits(self):
        disk = ("plan", "disk-wait", "disk", "report")
        logs = ("plan", "log-wait", "logs", "report")
        policy = Policies(critical=Mock(side_effect=[disk, disk, logs]))
        self.assertEqual(play(policy, "path-disk")[-1], "finish_ms=27")
        policy.critical.assert_called_once_with(FLOW, "report")
        self.assertEqual(play(policy, "path-tie")[-1], "finish_ms=24")
        self.assertEqual(play(policy, "path-logs")[-1], "finish_ms=24")
        self.assertEqual(policy.critical.call_args.args[0][3].ms, 1)

    def test_path_cannot_skip_dependency(self):
        for path in ((), ("disk", "report"), ("plan", "logs", "report"), ("unknown", "report")):
            with self.assertRaises(ValueError):
                play(Policies(critical=Mock(return_value=path)), "path-disk")

    def test_load_uses_direct_children_only(self):
        policy = Policies(exclusive=Mock(return_value=2), concurrency=Mock(return_value={2: 7, 0: 2, 1: 7}))
        self.assertEqual(play(policy, "load-tools")[-2:], ("load_ms={0: 2, 1: 7, 2: 7}", "child_ms=21"))
        policy.concurrency.assert_called_once_with(TRACE[2], TRACE[3:5])

    def test_load_conservation(self):
        for bins in ({0: 3, 1: 5, 2: 8}, {0: 2, 1: 14}, {0: 2, 1: 7, 2: 6}, {0: 2, 3: 14}):
            policy = Policies(exclusive=Mock(return_value=2), concurrency=Mock(return_value=bins))
            with self.assertRaises(ValueError):
                play(policy, "load-tools")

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
