import unittest
from unittest.mock import Mock

from .disk_alarm import LIMITS, SOON, STEADY
from .risk_answers import Inventory, SCOPE, play
from .runtime import Policies


class RiskAnswerTests(unittest.TestCase):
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
