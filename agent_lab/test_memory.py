"""用固定的策略输出来验证归档与执行器间的边界。"""

import unittest
from unittest.mock import Mock

from .__main__ import CLAIMS
from .memory import ARCHIVE, recall, render_quotes, search
from .runtime import Policies


class MemoryTest(unittest.TestCase):
    def test_citation_gate_uses_only_retrieved_notes(self):
        policy = Policies(visible=Mock(return_value=("m1", "m4", "m5")),
                          rank=Mock(return_value=("m4", "m1")), cite=Mock(return_value=True))
        notes = search(policy, "lin", "db", "disk logs", 2)
        result = render_quotes(policy, notes, CLAIMS["cite"])
        policy.cite.assert_called_once_with((ARCHIVE[3], ARCHIVE[0]), CLAIMS["cite"])
        self.assertEqual(result, "[m4] logs disk\n[m1] quota")

    def test_rejected_quotes_are_not_echoed(self):
        for decision in (False, None, 1):
            policy = Policies(cite=Mock(return_value=decision))
            result = render_quotes(policy, (ARCHIVE[3], ARCHIVE[0]), CLAIMS["mismatch"])
            self.assertEqual(result, "引用被拒绝")

    def test_ranker_only_sees_selected_candidates(self):
        policy = Policies(visible=Mock(return_value=("m1", "m4")),
                          rank=Mock(return_value=("m4",)))
        result = search(policy, "lin", "db", "logs", 1)
        policy.rank.assert_called_once_with((ARCHIVE[0], ARCHIVE[3]), "logs", 1)
        self.assertEqual(result, (ARCHIVE[3],))

    def test_ranker_cannot_widen_scope(self):
        for keys in [("m2",), ("m5",), ("m1", "m1"), ("m1", "m4")]:
            policy = Policies(visible=Mock(return_value=("m1", "m4")),
                              rank=Mock(return_value=keys))
            with self.subTest(keys=keys), self.assertRaises(ValueError):
                search(policy, "lin", "db", "logs", 2 if keys == ("m1", "m1") else 1)

    def test_rehydrate_original_notes(self):
        visible = Mock(return_value=("m1", "m4"))
        result = recall(Policies(visible=visible), "lin", "db")
        visible.assert_called_once_with(ARCHIVE, "lin", "db")
        self.assertEqual(result, (ARCHIVE[0], ARCHIVE[3]))

    def test_reject_bad_selection(self):
        for keys in [("m1", "m2"), ("m3",), ("missing",), ("m1", "m1"), ["m1"], (1,)]:
            with self.subTest(keys=keys), self.assertRaises(ValueError):
                recall(Policies(visible=Mock(return_value=keys)), "lin", "db")

    def test_no_policy_no_access(self):
        with self.assertRaisesRegex(ValueError, "LAB-08"):
            recall(Policies(), "lin", "db")
