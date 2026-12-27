import unittest
from unittest.mock import Mock

from .fleet import B, C, FRESH, QUEUE, ROUTES, play
from .runtime import Policies


class FleetTests(unittest.TestCase):
    def test_demo_keeps_original_queue(self):
        lines = play(Policies(), "fleet-demo")
        self.assertEqual(len(lines), len(QUEUE))
        self.assertIn("c/1 sample@13 billing/east", lines)

    def test_coalesced_order_reaches_batcher(self):
        ready = (B, C, FRESH)
        hook = Mock(return_value=((B, FRESH), (C,)))
        policy = Policies(due_timers=Mock(return_value=ready), collector_batches=hook)
        self.assertEqual(play(policy, "fleet-pair"), ("b,a", "c"))
        hook.assert_called_once_with(ready, ROUTES, 2)

    def test_cross_tenant_group_blocked(self):
        policy = Policies(due_timers=Mock(return_value=(B, C)), collector_batches=Mock(return_value=((B, C),)))
        with self.assertRaisesRegex(ValueError, "范围"):
            play(policy, "fleet-pair")

    def test_duplicate_cannot_replace_missing_volume(self):
        policy = Policies(due_timers=Mock(return_value=(B, C)), collector_batches=Mock(return_value=((B, B),)))
        with self.assertRaisesRegex(ValueError, "重复"):
            play(policy, "fleet-pair")
