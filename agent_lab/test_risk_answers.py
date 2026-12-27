import unittest
from unittest.mock import Mock

from .disk_alarm import LIMITS, SOON, STEADY
from .risk_answers import Claim, Inventory, SCOPE, Verdict, play
from .runtime import Policies


class RiskAnswerTests(unittest.TestCase):
    def test_only_approved_sources_are_shown(self):
        policy = Policies(match_samples=Mock(return_value={"b": SOON, "a": None}),
                          disk_risk=Mock(return_value="unknown"), audit_proof=Mock(return_value=True),
                          risk_inventory=Mock(return_value=Inventory(("b",), ("d",), ("a",), ("e",))))
        self.assertEqual(play(policy, "proof-any")[-1], "是。依据卷 b 的预测。")
        self.assertEqual(play(policy, "proof-unsure")[-1], "无法确定。")

    def test_proof_demo_shows_three_citation_sets(self):
        self.assertEqual(len(play(Policies(), "proof-demo")), 5)

    def test_masking_keeps_denominator_and_missing_facts(self):
        def inspect(scope, draft, assess):
            assess(frozenset({"a", "b"}))
            assess(frozenset())
            return False

        data = Inventory(("b",), ("d",), ("a",), ("e",))
        policy = Policies(match_samples=Mock(return_value={"b": SOON, "a": None}),
                          disk_risk=Mock(return_value="unknown"), risk_inventory=Mock(return_value=data),
                          count_claim=Mock(return_value=Verdict(0, 4, "unknown")), audit_proof=inspect)
        self.assertEqual(play(policy, "proof-wrong"), ("退回草稿。",))
        first, second = policy.count_claim.call_args_list
        self.assertEqual(first.args[0], Inventory(("b",), (), ("a", "d", "e"), ()))
        self.assertEqual(second.args[0], Inventory((), (), SCOPE, ()))

    def test_bad_approval_cannot_publish_foreign_citation(self):
        policy = Policies(match_samples=Mock(return_value={"b": None, "a": None}),
                          disk_risk=Mock(return_value="unknown"),
                          risk_inventory=Mock(return_value=Inventory((), (), SCOPE, ())),
                          audit_proof=Mock(return_value=True))
        with self.assertRaisesRegex(ValueError, "范围外"):
            play(policy, "proof-foreign")

    def test_question_passes_all_four_groups(self):
        data = Inventory(("b",), ("d",), ("a",), ("e",))
        policy = Policies(match_samples=Mock(return_value={"b": SOON, "a": None}),
                          disk_risk=Mock(return_value="unknown"), risk_inventory=Mock(return_value=data),
                          count_claim=Mock(return_value=Verdict(1, 3, "unknown")))
        lines = play(policy, "count-one")
        policy.count_claim.assert_called_once_with(data, Claim("exactly", 1))
        self.assertIn("恰好 1", lines[0])
        self.assertIn("无法确定", lines[1])

    def test_count_above_authorized_scope_is_blocked(self):
        data = Inventory((), (), SCOPE, ())
        policy = Policies(match_samples=Mock(return_value={"b": None, "a": None}),
                          disk_risk=Mock(return_value="unknown"), risk_inventory=Mock(return_value=data),
                          count_claim=Mock(return_value=Verdict(0, 5, "unknown")))
        with self.assertRaisesRegex(ValueError, "数量"):
            play(policy, "count-all")

    def test_demo_uses_only_authorized_volumes(self):
        self.assertEqual(play(Policies(), "inventory-demo")[0], "ops=a,b,d,e now=15 deadline=55")

    def test_combines_live_and_cached_time_bases(self):
        hook = Mock(return_value=Inventory(("b",), ("d",), ("a",), ("e",)))
        policy = Policies(match_samples=Mock(return_value={"b": SOON, "a": None}),
                          disk_risk=Mock(side_effect=["urgent", "unknown", "watch", "clear"]),
                          risk_inventory=hook)
        self.assertIn("缺数据=a", play(policy, "inventory-gap"))
        hook.assert_called_once_with(SCOPE, {"b": "urgent", "a": "unknown", "d": "watch", "e": "clear"})
        self.assertEqual(policy.disk_risk.call_args_list[2].args, (STEADY, 12, 15, LIMITS))

    def test_unauthorized_output_blocked(self):
        policy = Policies(match_samples=Mock(return_value={"b": None, "a": None}),
                          disk_risk=Mock(return_value="unknown"),
                          risk_inventory=Mock(return_value=Inventory(("c",), (), (), ())))
        with self.assertRaisesRegex(ValueError, "授权卷"):
            play(policy, "inventory-empty")
