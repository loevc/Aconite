"""固定调度结果只覆盖演练路径。"""

import unittest
from unittest.mock import Mock

from .planning import CYCLIC, DIAGNOSIS, MISSING, execute
from .runtime import Policies, run


class PlanTest(unittest.TestCase):
    def test_priority_changes_evidence_under_same_budget(self):
        batches = [("status",), ("disk", "logs")]
        fifo = execute(Policies(ready=Mock(side_effect=batches)), DIAGNOSIS, limit=2)
        priority = Mock(side_effect=["status", "logs"])
        policy = Policies(ready=Mock(side_effect=batches), priority=priority)
        scores = {"disk": 3, "logs": 8}
        ranked = execute(policy, DIAGNOSIS, scores=scores, limit=2)
        priority.assert_called_with(("disk", "logs"), scores)
        self.assertEqual(fifo.attempts, ["status", "disk"])
        self.assertEqual(ranked.attempts, ["status", "logs"])
        self.assertEqual((fifo.steps, ranked.steps), (2, 2))
        self.assertEqual(ranked.result, "步数耗尽")

    def test_priority_cannot_choose_outside_ready_batch(self):
        policy = Policies(ready=Mock(return_value=("status",)), priority=Mock(return_value="disk"))
        with self.assertRaisesRegex(ValueError, "就绪集合"):
            execute(policy, DIAGNOSIS, scores={"disk": 99})

    def test_leaf_failure_preserves_other_branch(self):
        policy = Policies(ready=Mock(side_effect=[("status",), ("disk",), ("logs",)]),
                          blocked=Mock(return_value=()), report=Mock())
        state = execute(policy, DIAGNOSIS, failures={"disk": "denied"}, isolate=True)
        policy.blocked.assert_called_once_with(DIAGNOSIS, frozenset({"disk"}))
        self.assertEqual(state.failed, ["disk"])
        self.assertEqual([e.tool for e in state.events], ["status", "logs"])
        self.assertEqual(state.result, "计划未完整执行")
        policy.report.assert_not_called()

    def test_root_failure_leaves_no_runnable_step(self):
        policy = Policies(ready=Mock(return_value=("status",)),
                          blocked=Mock(return_value=("disk", "logs")))
        state = execute(policy, DIAGNOSIS, failures={"status": "denied"}, isolate=True)
        self.assertEqual(state.attempts, ["status"])
        self.assertEqual(state.skipped, ("disk", "logs"))
        self.assertEqual(state.events, [])

    def test_retry_precedes_isolation(self):
        policy = Policies(ready=Mock(return_value=("status",)), retry=Mock(return_value=True),
                          blocked=Mock())
        state = execute(policy, DIAGNOSIS, failures={"status": "busy"}, isolate=True, limit=2)
        self.assertEqual(state.attempts, ["status", "status"])
        self.assertEqual(state.failed, [])
        policy.blocked.assert_not_called()

    def test_blocked_cannot_erase_success(self):
        policy = Policies(ready=Mock(side_effect=[("status",), ("disk",)]),
                          blocked=Mock(return_value=("status",)))
        with self.assertRaisesRegex(ValueError, "已完成"):
            execute(policy, DIAGNOSIS, failures={"disk": "denied"}, isolate=True)

    def test_preflight_rejects_before_first_decision(self):
        for plan, verdict in [(CYCLIC, "cycle"), (MISSING, "missing")]:
            policy = Policies(validate=Mock(return_value=verdict), ready=Mock(), allow=Mock())
            result = execute(policy, plan)
            policy.validate.assert_called_once_with(plan)
            self.assertEqual(result.result, "计划拒绝 " + verdict)
            self.assertEqual((result.steps, result.attempts), (0, []))
            policy.ready.assert_not_called()
            policy.allow.assert_not_called()

    def test_custom_plan_requires_explicit_verdict(self):
        for validate in [None, Mock(return_value=True), Mock(return_value="unknown")]:
            with self.subTest(validate=validate), self.assertRaises(ValueError):
                execute(Policies(validate=validate), CYCLIC)

    def test_valid_plan_enters_scheduler(self):
        policy = Policies(validate=Mock(return_value="ok"), ready=Mock(return_value=("status",)))
        self.assertEqual(execute(policy, DIAGNOSIS, limit=1).attempts, ["status"])

    def test_scheduler_sees_full_history_and_report_uses_execution_order(self):
        policy = Policies(ready=Mock(side_effect=[("status",), ("disk", "logs"), ("logs",)]),
                          decode=Mock(), window=Mock(), report=Mock(return_value="ok"))
        state = execute(policy, DIAGNOSIS)
        self.assertEqual(state.attempts, ["status", "disk", "logs"])
        self.assertEqual(state.steps, 4)
        policy.ready.assert_called_with(DIAGNOSIS, frozenset({"status", "disk"}))
        policy.decode.assert_not_called()
        policy.window.assert_not_called()
        policy.report.assert_called_once_with(tuple(state.events))

    def test_timeout_does_not_complete_node(self):
        policy = Policies(ready=Mock(side_effect=[("status",), ("disk",), ("disk",)]),
                          retry=Mock(return_value=True))
        state = execute(policy, DIAGNOSIS, failures={"disk": "timeout"}, limit=3)
        self.assertEqual(state.attempts, ["status", "disk", "disk"])
        self.assertEqual(len(state.events), 2)
        self.assertEqual(policy.ready.call_args_list[1], policy.ready.call_args_list[2])
        self.assertEqual(state.result, "步数耗尽")

    def test_schedule_grants_no_permission(self):
        policy = Policies(ready=Mock(return_value=("status",)), allow=Mock(return_value=False))
        state = execute(policy, DIAGNOSIS)
        self.assertEqual(state.attempts, [])
        self.assertEqual(state.result, "策略拒绝")

    def test_ineligible_selection_never_reaches_dispatch(self):
        for batch in [(), ("disk",), ("restart",), None]:
            policy = Policies(ready=Mock(return_value=batch), allow=Mock())
            with self.subTest(batch=batch), self.assertRaises(ValueError):
                execute(policy, DIAGNOSIS)
            policy.allow.assert_not_called()

    def test_conflicting_decision_sources(self):
        with self.assertRaises(ValueError):
            run(Policies(), decide=Mock(), select=Mock())
