"""只验证运行时契约，避免提供练习答案。"""

import unittest
from unittest.mock import Mock

from .runtime import Event, Policies, run


class RuntimeTest(unittest.TestCase):
    def test_demo(self):
        result = run(Policies())
        self.assertEqual(result.events, [
            Event("status", "stopped"), Event("logs", "no space"), Event("disk", "100%")
        ])
        self.assertEqual(result.result, "脚本结束")

    def test_failure_consumes_budget_without_evidence(self):
        retry = Mock(return_value=True)
        policy = Policies(retry=retry)
        result = run(policy, failures={"logs": "timeout"}, limit=3)
        retry.assert_called_once_with("timeout", 1, 2)
        self.assertEqual(result.attempts, ["status", "logs", "logs"])
        self.assertEqual(len(result.events), 2)
        self.assertEqual(result.result, "步数耗尽")

    def test_reauthorization_on_retry(self):
        policy = Policies(allow=Mock(side_effect=[True, False]), retry=lambda *_: True)
        result = run(policy, failures={"status": "busy"})
        self.assertEqual(result.attempts, ["status"])
        self.assertEqual(result.events, [])
        self.assertEqual(result.result, "策略拒绝")

    def test_loop_guard_precedes_dispatch(self):
        guard = Mock(side_effect=[False, True])
        result = run(Policies(decode=lambda _: "disk", repeat=guard))
        guard.assert_called_with(("disk",), "disk", 2)
        self.assertEqual(result.attempts, ["disk"])
        self.assertEqual(result.result, "重复调用")

    def test_bad_decision_stops_before_authorization(self):
        allow = Mock()
        policy = Policies(decode=Mock(side_effect=ValueError), allow=allow)
        self.assertEqual(run(policy).result, "决策无效")
        allow.assert_not_called()

    def test_report_reads_full_history(self):
        decision = Mock(side_effect=["one", "two"])
        report = Mock(return_value="done")
        policy = Policies(decode=Mock(side_effect=["logs", None]),
                          window=lambda *_: (), report=report)
        result = run(policy, decide=decision)
        decision.assert_called_with(())
        report.assert_called_once_with((Event("logs", "no space"),))
        self.assertEqual(result.result, "done")

    def test_unknown_tool_has_no_handler(self):
        policy = Policies(decode=lambda _: "restart", allow=lambda *_: True)
        self.assertEqual(run(policy).attempts, [])
