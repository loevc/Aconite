import unittest
from unittest.mock import Mock

from .plan_scan import MIXED, Cursor, batch, play
from .runtime import Policies
from .write_quota import COPY, SKIP, START, TOP


class PlanScanTests(unittest.TestCase):
    def test_demo_keeps_script_order(self):
        self.assertEqual(play(Policies(), "rank-demo"), ("skip / copy / split", "skip / top", "candidates=6"))

    def test_carry_keeps_infeasible_candidates_in_order(self):
        hook = Mock(side_effect=[(COPY, SKIP), None])
        policy = Policies(plan_at=hook)
        self.assertEqual(play(policy, "rank-carry"), ("copy/skip",))
        hook.assert_called_once_with(MIXED, 2)
        self.assertEqual(play(policy, "rank-end"), ("end",))
        hook.assert_called_with(MIXED, 6)

    def test_failed_candidate_consumes_one_probe(self):
        def scripted(cursor, total, budget, probe):
            self.assertEqual((cursor.offset, total, budget), (3, 6, 1))
            self.assertIsNone(probe(3))
            return Cursor(4, cursor.witnesses)

        policy = Policies(scan_batch=scripted, plan_at=Mock(return_value=(COPY, TOP)),
                          reserve_write=Mock(side_effect=[START, None]))
        self.assertEqual(batch(policy, MIXED, Cursor(3, ((0, 0), (2, 2))), 1).offset, 4)
        self.assertEqual(policy.reserve_write.call_count, 2)

    def test_invalid_probe_is_blocked_before_lookup(self):
        for index, budget in ((1, 1), (0, 0), (False, 1)):
            policy = Policies(scan_batch=lambda c, n, b, probe: probe(index), plan_at=Mock())
            with self.assertRaisesRegex(ValueError, "越界"):
                batch(policy, MIXED, Cursor(), budget)
            policy.plan_at.assert_not_called()

    def test_cannot_advance_without_probing(self):
        with self.assertRaisesRegex(ValueError, "进度"):
            play(Policies(scan_batch=Mock(return_value=Cursor(2))), "batch-short")
