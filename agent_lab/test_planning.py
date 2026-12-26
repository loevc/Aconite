"""固定调度结果只覆盖演练路径。"""

import unittest
from unittest.mock import Mock

from .planning import DIAGNOSIS, execute
from .runtime import Policies, run


class PlanTest(unittest.TestCase):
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
