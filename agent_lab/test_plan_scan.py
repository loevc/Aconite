import unittest
from unittest.mock import Mock

from .plan_scan import MIXED, Cursor, batch, play
from .runtime import Policies
from .write_quota import COPY, SKIP, START, TOP, Finding, Space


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

    def test_failed_candidate_cannot_be_cited_as_zero(self):
        def scripted(cursor, total, budget, probe):
            self.assertIsNone(probe(3))
            return Cursor(4, ((0, 3),))

        policy = Policies(scan_batch=scripted, plan_at=Mock(return_value=(COPY, TOP)),
                          reserve_write=Mock(return_value=None))
        with self.assertRaisesRegex(ValueError, "证据与探测结果不符"):
            batch(policy, MIXED, Cursor(3), 1)

    def test_pause_withholds_partial_verdict(self):
        policy = Policies(scan_decision=Mock(return_value="pause"),
                          explain_counts=Mock(return_value=Finding("infeasible", None, None)))
        lines = play(policy, "scan-pause")
        self.assertIn("待续查", lines[-1])
        self.assertNotIn("无可行计划", lines)

    def test_early_exit_uses_only_three_probes(self):
        cursors = iter([Cursor(1, ((0, 0),)), Cursor(2, ((0, 0),)), Cursor(3, ((0, 0), (2, 2)))])

        def scripted(cursor, total, budget, probe):
            self.assertEqual(budget, 1)
            probe(cursor.offset)
            return next(cursors)

        empty = Finding("infeasible", None, None)
        negative = Finding("no", None, 0)
        mixed = Finding("unknown", 2, 0)
        policy = Policies(scan_decision=Mock(side_effect=["probe"] * 3 + ["publish"]),
                          explain_counts=Mock(side_effect=[empty, negative, negative, mixed]),
                          plan_at=Mock(side_effect=lambda waves, i: ((SKIP, SKIP), (SKIP, TOP), (COPY, SKIP))[i]),
                          reserve_write=Mock(side_effect=[START] * 4 + [Space((0, 0, 3, 3), 0)] * 2),
                          scan_batch=scripted)
        lines = play(policy, "scan-split")
        self.assertEqual(lines[-3:], ("无法确定", "支持 2 个卷：copy/skip", "反驳 0 个卷：skip/skip"))
        policy.scan_decision.assert_called_with(mixed, 3, 3)
        self.assertEqual(policy.reserve_write.call_count, 6)

    def test_hard_limit_even_when_policy_requests_more(self):
        policy = Policies(scan_decision=Mock(return_value="probe"),
                          explain_counts=Mock(return_value=Finding("infeasible", None, None)),
                          plan_at=Mock(return_value=(COPY, MIXED[0][2])), reserve_write=Mock(return_value=None))

        def scripted(cursor, total, budget, probe):
            self.assertIsNone(probe(0))
            return Cursor(1)

        policy.scan_batch = scripted
        with self.assertRaisesRegex(ValueError, "搜索边界"):
            play(policy, "scan-none")
        policy.reserve_write.assert_called_once()
