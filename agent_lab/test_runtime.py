"""只验证运行时契约，避免提供练习答案。"""

import unittest
from unittest.mock import Mock

from .__main__ import INTERRUPTED, SCENARIOS
from .replay import replay
from .runtime import Event, Policies, run


class RuntimeTest(unittest.TestCase):
    def test_replay_without_retry_exposes_timeout(self):
        normal, timeout, denied = replay(Policies())
        self.assertEqual(normal.actual, normal.expected)
        self.assertNotEqual(timeout.actual, timeout.expected)
        self.assertEqual(denied.actual, denied.expected)

    def test_replay_starts_each_trial_fresh(self):
        retry = Mock(side_effect=[True, False])
        trials = replay(Policies(retry=retry))
        self.assertEqual(retry.call_count, 2)
        for trial in trials:
            self.assertEqual(trial.actual, trial.expected)

    def test_resume_reuses_attempts_and_counts_finish(self):
        remaining = Mock(side_effect=[3, 2])
        guard = Mock(return_value=False)
        policy = Policies(remaining=remaining, repeat=guard)
        full = run(policy, **SCENARIOS["resume"])
        remaining.assert_called_once_with(INTERRUPTED, 6)
        self.assertEqual(guard.call_args_list[0].args, (("status", "logs"), "logs", 2))
        self.assertEqual((full.steps, full.result), (5, "脚本结束"))
        tight = run(policy, **SCENARIOS["tight"])
        remaining.assert_called_with(INTERRUPTED, 4)
        self.assertEqual((tight.steps, tight.result), (4, "步数耗尽"))
        self.assertEqual(full.events, tight.events)
        self.assertEqual(tight.attempts, ["status", "logs", "logs", "disk"])
        self.assertEqual(len(INTERRUPTED.events), 1)

    def test_resume_still_checks_permission(self):
        policy = Policies(remaining=lambda *_: 1, allow=lambda *_: False)
        result = run(policy, checkpoint=INTERRUPTED)
        self.assertEqual(result.result, "策略拒绝")
        self.assertEqual(result.steps, 3)
        self.assertEqual(tuple(result.attempts), INTERRUPTED.attempts)

    def test_no_remaining_steps_means_no_decision(self):
        decide = Mock()
        result = run(Policies(remaining=lambda *_: 0), decide=decide, checkpoint=INTERRUPTED)
        decide.assert_not_called()
        self.assertEqual(result.steps, 2)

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
