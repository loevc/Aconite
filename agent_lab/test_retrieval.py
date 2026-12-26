"""固定评分回调验证检索路径和权限范围。"""

import unittest
from unittest.mock import Mock

from .retrieval import VECTORS, play
from .runtime import Policies


class RetrievalTest(unittest.TestCase):
    def test_semantic_scores_only_visible_notes(self):
        policy = Policies(visible=Mock(return_value=("m1", "m4", "m5")),
                          cosine=Mock(side_effect=[0.5, 0.5, -0.2]))
        lines = play(policy, "semantic")
        self.assertEqual([call.args[1] for call in policy.cosine.call_args_list], list(VECTORS.values()))
        self.assertEqual(lines[-1], "向量召回 ('m1', 'm4')")

    def test_rejected_note_never_reaches_scorer(self):
        policy = Policies(visible=Mock(return_value=("m2",)), cosine=Mock())
        with self.assertRaises(ValueError):
            play(policy, "semantic")
        policy.cosine.assert_not_called()

    def test_lexical_scope_is_checked(self):
        policy = Policies(visible=Mock(return_value=("m1",)), cosine=Mock(return_value=1.),
                          rank=Mock(return_value=("m2",)))
        with self.assertRaisesRegex(ValueError, "关键词结果越界"):
            play(policy, "synonym")
