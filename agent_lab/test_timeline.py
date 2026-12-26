from unittest import TestCase
from unittest.mock import Mock

from .runtime import Policies
from .timeline import HISTORY, play


class TimelineTests(TestCase):
    def test_cutoffs(self):
        lookup = Mock(side_effect=[("s1",), ("s1", "s2")])
        policy = Policies(asof=lookup)
        self.assertEqual(play(policy, "as-known")[-1], "visible=s1")
        lookup.assert_called_with(HISTORY, 10, 10)
        self.assertEqual(play(policy, "late-event")[-1], "visible=s1,s2")
        lookup.assert_called_with(HISTORY, 10, 14)

    def test_bad_history(self):
        for keys in (("s3",), ("s2",), ("other",), ("s1", "s1"), ["s1"]):
            with self.assertRaises(ValueError):
                play(Policies(asof=Mock(return_value=keys)), "as-known")

    def test_retraction_boundary(self):
        policy = Policies(asof=Mock(return_value=("s1", "s2")),
                          retract=Mock(side_effect=[("s1", "s2"), ("s1",), ("s2",)]))
        self.assertEqual(play(policy, "before-retract")[-1], "retained=s1,s2")
        self.assertEqual(play(policy, "after-retract")[-1], "retained=s1")
        self.assertEqual(policy.retract.call_args.args[2], 15)
        with self.assertRaisesRegex(ValueError, "撤回"):
            play(policy, "after-retract")

    def test_status_sources(self):
        policy = Policies(asof=Mock(return_value=("s1", "s2", "s4")),
                          retract=Mock(side_effect=[("s1", "s2", "s4"), ("s1", "s4")]),
                          project=Mock(side_effect=[("s2", "s4"), ("s4",)]))
        self.assertEqual(play(policy, "split-status")[-2:], ("sources=s2,s4", "status=conflict"))
        self.assertEqual(play(policy, "settled-status")[-2:], ("sources=s4", "status=running"))
        rows, field = policy.project.call_args.args
        self.assertEqual((tuple(r.key for r in rows), field), (("s1", "s4"), "status"))

    def test_live_probe(self):
        policy = Policies(asof=Mock(return_value=("s1", "s2", "s4")),
                          retract=Mock(return_value=("s1", "s4")),
                          project=Mock(return_value=("s4",)),
                          refresh=Mock(side_effect=[False, True, 1]))
        self.assertEqual(play(policy, "probe-fresh")[-2], "live logs=no space")
        self.assertEqual(play(policy, "probe-expired")[-2], "live status=stopped")
        self.assertEqual(policy.refresh.call_args.args[1:], (16, 7))
        with self.assertRaisesRegex(ValueError, "布尔"):
            play(policy, "probe-expired")

    def test_review_only_observes_this_run(self):
        policy = Policies(asof=Mock(return_value=("s1", "s2", "s4")),
                          retract=Mock(return_value=("s1", "s2", "s4")),
                          project=Mock(return_value=("s2", "s4")),
                          refresh=Mock(return_value=True),
                          reconcile=Mock(side_effect=["supported", "unchecked"]))
        self.assertEqual(play(policy, "review-conflict")[-1], "comparison=supported")
        rows, events = policy.reconcile.call_args.args
        self.assertEqual(tuple(r.key for r in rows), ("s2", "s4"))
        self.assertEqual([(e.tool, e.value) for e in events], [("status", "stopped")])
        denied = Policies(asof=policy.asof, retract=policy.retract, project=policy.project,
                          refresh=policy.refresh, reconcile=policy.reconcile, allow=lambda *_: False)
        self.assertEqual(play(denied, "review-conflict")[-2:], ("策略拒绝", "comparison=unchecked"))
        self.assertEqual(policy.reconcile.call_args.args[1], ())
