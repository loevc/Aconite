import unittest
from unittest.mock import Mock

from .plan_scan import MIXED, play
from .runtime import Policies
from .write_quota import COPY, SKIP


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
