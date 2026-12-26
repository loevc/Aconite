"""固定评分回调验证检索路径和权限范围。"""

import unittest
from unittest.mock import Mock

from .memory import Citation
from .retrieval import QUERIES, Scores, Span, VECTORS, play, prioritize
from .runtime import Policies


class RetrievalTest(unittest.TestCase):
    def test_ranked_hints_affect_only_ready_plan_nodes(self):
        scores = {"status": 0, "disk": 1, "logs": 2}
        policy = Policies(visible=Mock(return_value=("m1", "m4", "m5")),
                          cosine=Mock(side_effect=[0.9, 0.8, 0]), rank=Mock(return_value=("m4",)),
                          fuse=Mock(return_value=("m4", "m1")), boost=Mock(return_value=scores),
                          ready=Mock(side_effect=[("status",), ("disk", "logs")]),
                          priority=Mock(side_effect=["status", "logs"]))
        lines = play(policy, "plan-logs")
        policy.boost.assert_called_once_with(("m4", "m1"), {"m1": ("disk",), "m4": ("logs",)},
                                             frozenset(scores))
        self.assertEqual(policy.priority.call_args_list[0].args, (("status",), scores))
        self.assertEqual(lines[-3], "实际调用 ['status', 'logs']")
        self.assertNotIn("busy", lines[-2])
        self.assertEqual(lines[-1], "步数耗尽")

    def test_scores_do_not_add_tools_or_bypass_authorization(self):
        scores = {"status": 0, "disk": 1, "logs": 2}
        policy = Policies(boost=Mock(return_value=scores | {"restart": 99}), ready=Mock())
        with self.assertRaisesRegex(ValueError, "工具范围"):
            prioritize(policy, ("m4",))
        policy.ready.assert_not_called()
        policy.boost.return_value = scores
        policy.ready.return_value = ("status",)
        policy.priority = Mock(return_value="status")
        policy.allow = Mock(return_value=False)
        self.assertEqual(prioritize(policy, ("m4",))[-1], "策略拒绝")

    def test_excerpts_use_fusion_order_and_original_text(self):
        policy = Policies(visible=Mock(return_value=("m1", "m4", "m5")),
                          cosine=Mock(side_effect=[0.9, 0.8, 0.]), rank=Mock(return_value=("m4",)),
                          fuse=Mock(return_value=("m4", "m1")), cite=Mock(return_value=True),
                          spans=Mock(return_value=(Span("m4", 0, 9), Span("m1", 5, 10))))
        lines = play(policy, "extract")
        selected, claims = policy.cite.call_args.args
        self.assertEqual([n.key for n in selected], ["m4", "m1"])
        self.assertEqual(claims, (Citation("m4", "logs disk"), Citation("m1", "quota")))
        self.assertEqual(lines[-1], "[m4] logs disk\n[m1] quota")

    def test_visible_but_not_retrieved_note_cannot_be_quoted(self):
        policy = Policies(visible=Mock(return_value=("m1", "m4", "m5")),
                          cosine=Mock(side_effect=[0.9, 0.8, 0.]), rank=Mock(return_value=("m4",)),
                          fuse=Mock(return_value=("m4", "m1")), cite=Mock(),
                          spans=Mock(return_value=(Span("m5", 0, 6),)))
        self.assertEqual(play(policy, "foreign-span")[-1], "摘录被拒绝")
        policy.cite.assert_not_called()

    def test_eval_includes_empty_rankings_and_weights_queries_equally(self):
        policy = Policies(visible=Mock(return_value=("m1", "m4", "m5")),
                          cosine=Mock(return_value=0.), rank=Mock(return_value=()), fuse=Mock(return_value=()),
                          measure=Mock(side_effect=[Scores(1, 1, 1)] * 3 + [Scores(0, 0, 0)] * 9))
        lines = play(policy, "eval-two")
        self.assertEqual(policy.measure.call_count, 3 * len(QUERIES))
        self.assertEqual(policy.measure.call_args.args, ((), QUERIES[-1].relevant, 2))
        self.assertEqual(lines[-1], "融合 P@2 0.250，R@2 0.250，MRR@2 0.250")

    def test_cutoff_applies_after_fusion(self):
        policy = Policies(visible=Mock(return_value=("m1", "m4")), cosine=Mock(side_effect=[0.9, 0.8]),
                          rank=Mock(return_value=("m4",)), fuse=Mock(return_value=("m4",)))
        self.assertEqual(play(policy, "fusion-one")[-1], "融合结果 ('m4',)")
        policy.fuse.assert_called_once_with(("m4",), ("m1", "m4"), 1, 60)

    def test_fusion_cannot_invent_or_repeat_candidates(self):
        for keys in (("m5",), ("m4", "m4"), ("m1", "m4")):
            policy = Policies(visible=Mock(return_value=("m1", "m4", "m5")),
                              cosine=Mock(side_effect=[0.9, 0.8, 0.]), rank=Mock(return_value=("m4",)),
                              fuse=Mock(return_value=keys))
            with self.subTest(keys=keys), self.assertRaisesRegex(ValueError, "融合结果"):
                play(policy, "fusion-one")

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
