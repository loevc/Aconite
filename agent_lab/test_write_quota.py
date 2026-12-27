import unittest
from unittest.mock import Mock

from .runtime import Policies
from .write_quota import COPY, SCOPE, SKIP, START, WAVES, Finding, Space, play


class QuotaTests(unittest.TestCase):
    def test_uses_authorized_volume_order(self):
        self.assertEqual(SCOPE, ("a", "b", "d", "e"))
        self.assertIn("skip", play(Policies(), "quota-demo")[-1])

    def test_exact_quota_exhaustion_is_a_valid_state(self):
        hook = Mock(return_value=Space((0, 0, 3, 3), 0))
        self.assertEqual(play(Policies(reserve_write=hook), "quota-copy"), ("free=(0, 0, 3, 3) quota=0",))
        hook.assert_called_once_with(SCOPE, START, COPY)

    def test_short_quota_returns_no_partial_result(self):
        self.assertEqual(play(Policies(reserve_write=Mock(return_value=None)), "quota-short"), ("infeasible",))

    def test_gap_preserves_only_reported_counts(self):
        hook = Mock(return_value={2: ("copy",), 0: ("skip",)})
        reserve = Mock(return_value=None)
        policy = Policies(reserve_write=reserve, reachable_counts=hook)
        self.assertEqual(play(policy, "reach-gap"), ("full=0 path=skip", "full=2 path=copy"))
        start, waves, apply = hook.call_args.args
        self.assertEqual((start, waves), (START, WAVES["reach-gap"]))
        self.assertIsNone(apply(start, COPY))
        reserve.assert_called_once_with(SCOPE, start, COPY)

    def test_no_complete_path(self):
        self.assertEqual(play(Policies(reachable_counts=Mock(return_value={})), "reach-blocked"), ("infeasible",))

    def test_witnesses_replay_independently(self):
        reserve = Mock(side_effect=[Space((0, 0, 3, 3), 0), START])
        policy = Policies(reserve_write=reserve, reachable_counts=Mock(return_value={2: ("copy",), 0: ("skip",)}),
                          explain_counts=Mock(return_value=Finding("unknown", 2, 0)))
        self.assertEqual(play(policy, "sparse-any"),
                         ("至少写满 1 个卷？无法确定", "支持 2 个卷：copy", "反驳 0 个卷：skip"))
        self.assertEqual([call.args for call in reserve.call_args_list], [(SCOPE, START, COPY), (SCOPE, START, SKIP)])

    def test_reject_invalid_witnesses(self):
        for results in ({}, {2: ()}, {2: ("fake",)}, {2: ("skip",)}):
            policy = Policies(reserve_write=Mock(return_value=START), reachable_counts=Mock(return_value=results),
                              explain_counts=Mock(return_value=Finding("yes", 2, None)))
            with self.assertRaises(ValueError):
                play(policy, "sparse-required")

    def test_reject_wrong_total(self):
        policy = Policies(reserve_write=Mock(return_value=START), reachable_counts=Mock(return_value={2: ("copy",)}),
                          explain_counts=Mock(return_value=Finding("yes", 2, None)))
        with self.assertRaisesRegex(ValueError, "数量不符"):
            play(policy, "sparse-required")

    def test_infeasible_is_distinct_from_no(self):
        policy = Policies(reachable_counts=Mock(return_value={}),
                          explain_counts=Mock(return_value=Finding("infeasible", None, None)))
        self.assertEqual(play(policy, "sparse-blocked"), ("至少写满 0 个卷？无可行计划",))
