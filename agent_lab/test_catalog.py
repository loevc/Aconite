"""验证目录、选择策略与执行器之间的数据传递。"""

import unittest
from unittest.mock import Mock

from .catalog import CASES, REGISTRY, discover, play, request_for
from .runtime import Audit, Policies, run


class CatalogTest(unittest.TestCase):
    def test_denial_and_tool_failure_have_distinct_audit_traces(self):
        for name, decisions, phases in (("audit", [True, False], ("check", "denied")),
                                        ("audit-failure", [True, True], ("check", "dispatch", "failure"))):
            policy = Policies(pack=Mock(return_value=("status", "logs")), expand=Mock(),
                              permit=Mock(side_effect=decisions), audit=Mock(return_value=()))
            play(policy, CASES[name])
            exported = policy.audit.call_args.args[0]
            self.assertEqual(exported[3:], tuple(Audit(2, "logs", phase) for phase in phases))
            self.assertNotIn("stopped", str(exported))

    def test_dropped_audit_event_does_not_change_calls(self):
        policy = Policies(pack=Mock(side_effect=[("status", "logs"), ("disk",)]),
                          expand=Mock(return_value="host"), permit=Mock(return_value=True),
                          audit=Mock(return_value=(2,)))
        lines = play(policy, CASES["audit-gap"])
        self.assertEqual(lines[1], "调用顺序 ['status', 'logs', 'disk']")
        self.assertNotIn("2 logs dispatch", lines)
        self.assertIn("2 logs success", lines)

    def test_retry_gets_its_own_audit_step(self):
        state = run(Policies(retry=Mock(return_value=True)), guard=Mock(return_value=True),
                    failures={"status": "busy"}, limit=2)
        self.assertEqual(state.audit[2], Audit(1, "status", "failure"))
        self.assertEqual(state.audit[5], Audit(2, "status", "success"))

    def test_permission_is_checked_with_fresh_snapshot(self):
        policy = Policies(pack=Mock(return_value=("status", "logs")), expand=Mock(),
                          permit=Mock(side_effect=[True, False]))
        lines = play(policy, CASES["revoked"])
        first, second = policy.permit.call_args_list
        self.assertFalse(first.args[1][1].revoked)
        self.assertTrue(second.args[1][1].revoked)
        self.assertEqual(second.args[0], request_for("logs"))
        self.assertEqual(lines[1:], ("调用顺序 ['status']", "执行授权拒绝"))
        policy.expand.assert_not_called()

    def test_expired_host_grant_at_boundary(self):
        policy = Policies(pack=Mock(side_effect=[("status", "logs"), ("disk",)]),
                          expand=Mock(return_value="host"), permit=Mock(side_effect=[True, True, 1]))
        lines = play(policy, CASES["expired"])
        request, snapshot, now = policy.permit.call_args.args
        self.assertEqual(request.resource, "host-a")
        self.assertEqual(now, snapshot[-1].end)
        self.assertEqual(lines[1:], ("调用顺序 ['status', 'logs']", "执行授权拒绝"))

    def test_expansion_replaces_domain_before_execution(self):
        policy = Policies(pack=Mock(side_effect=[("status", "logs"), ("disk",)]),
                          expand=Mock(return_value="host"))
        lines = play(policy, CASES["expand"])
        self.assertEqual(policy.pack.call_args.args, ((REGISTRY[3],), 6))
        self.assertEqual(policy.expand.call_args.args[-2:], (frozenset({"db"}), 1))
        self.assertEqual(lines[1], "调用顺序 ['status', 'logs', 'disk']")
        self.assertEqual(lines[-1], "脚本结束")

    def test_unavailable_tool_does_not_finalize_report(self):
        for name in ("scoped", "no-credit"):
            policy = Policies(pack=Mock(return_value=("status", "logs")),
                              expand=Mock(return_value=None), report=Mock())
            lines = play(policy, CASES[name])
            self.assertEqual(lines[1], "调用顺序 ['status', 'logs']")
            self.assertEqual(lines[-1], "缺少可用工具")
            policy.report.assert_not_called()

    def test_invalid_expansion_never_reopens_catalog(self):
        for name, domain in (("scoped", "host"), ("no-credit", "host"), ("expand", "db")):
            policy = Policies(pack=Mock(return_value=("status", "logs")),
                              expand=Mock(return_value=domain))
            with self.subTest(name=name), self.assertRaises(ValueError):
                play(policy, CASES[name])
            policy.pack.assert_called_once()

    def test_scope_is_applied_before_ranking(self):
        pack = Mock(return_value=("logs",))
        selected = discover(Policies(pack=pack), ("db",), 3)
        pack.assert_called_once_with((REGISTRY[0], REGISTRY[2]), 3)
        self.assertEqual(selected, (REGISTRY[2],))

    def test_bad_choices_do_not_reach_prompt(self):
        for names in (("restart",), ("disk",), ("logs", "logs"), ("logs", "status"),
                      ("status", "logs"), ["logs"]):
            with self.subTest(names=names), self.assertRaises(ValueError):
                discover(Policies(pack=Mock(return_value=names)), ("db",), 3)

    def test_display_recomputes_cost_from_registry(self):
        policy = Policies(pack=Mock(return_value=("status", "logs")))
        self.assertEqual(play(policy, CASES["catalog"])[1], "描述开销 6/6，总分 11")
