from unittest import TestCase
from unittest.mock import Mock

from .comparison import DRAFTS, HISTORY, MEASURES, PAIRS, Change, play
from .consistency import EDIT, NEW
from .runtime import Policies


class ComparisonTests(TestCase):
    def test_scripted_rewrite(self):
        def rounds(limit, propose, inspect):
            self.assertEqual(limit, 3)
            self.assertEqual(inspect(propose(None)), "cause")
            self.assertEqual(inspect(propose("cause")), "amount")
            final = propose("amount")
            self.assertEqual(inspect(final), "ok")
            return final

        policy = Policies(disk_pair=Mock(return_value=(20, 35)), measure_change=Mock(return_value=Change(15, 750)),
                          check_draft=Mock(side_effect=["cause", "amount", "ok"]), redraft=rounds)
        lines = play(policy, "rewrite-fixed")
        self.assertEqual(lines[-1], "磁盘使用率相对变化 +75.0% [3,6]")
        self.assertEqual(policy.disk_pair.call_count, 3)

    def test_unreviewed_or_rejected_draft_cannot_escape(self):
        def rejected(limit, propose, inspect):
            draft = propose(None)
            inspect(draft)
            return draft

        for hook in (rejected, lambda n, p, i: p(None), lambda n, p, i: p("ok")):
            policy = Policies(disk_pair=Mock(return_value=(20, 35)), measure_change=Mock(return_value=Change(15, 750)),
                              check_draft=Mock(return_value="cause"), redraft=hook)
            with self.assertRaises(ValueError):
                play(policy, "rewrite-limit")

    def test_invalid_reference_skips_arithmetic(self):
        policy = Policies(disk_pair=Mock(return_value=None), measure_change=Mock(),
                          check_draft=Mock(return_value="refs"))
        self.assertEqual(play(policy, "draft-reversed"), ("review=refs",))
        policy.measure_change.assert_not_called()
        policy.check_draft.assert_called_once_with(DRAFTS["draft-reversed"], None)

    def test_recompute_from_cited_rows(self):
        change = Change(15, 750)
        policy = Policies(disk_pair=Mock(return_value=(20, 35)), measure_change=Mock(return_value=change),
                          check_draft=Mock(return_value="amount"))
        self.assertEqual(play(policy, "draft-relative"), ("review=amount",))
        policy.measure_change.assert_called_once_with(20, 35)
        policy.check_draft.assert_called_once_with(DRAFTS["draft-relative"], change)
        policy.check_draft.return_value = "publish"
        with self.assertRaises(ValueError):
            play(policy, "draft-points")

    def test_unit_rendering(self):
        for case, value, expected in (
            ("delta-up", Change(15, 750), "points=+15 relative=+75.0%"),
            ("delta-down", Change(-1, -63), "points=-1 relative=-6.3%"),
            ("delta-zero", Change(7, None), "points=+7 relative=undefined"),
        ):
            hook = Mock(return_value=value)
            self.assertEqual(play(Policies(measure_change=hook), case), (expected,))
            hook.assert_called_once_with(*MEASURES[case])

    def test_reject_fractional_ticks(self):
        with self.assertRaises(ValueError):
            play(Policies(measure_change=Mock(return_value=Change(1, 62.5))), "delta-up")

    def test_demo_rows_match_citations(self):
        lines = play(Policies(), "pair-demo")
        self.assertEqual(lines[2], "[3] boot1/8 disk=20%")
        self.assertEqual(lines[5], "[6] boot2/7 disk=35%")
        self.assertEqual(len(lines), 8)

    def test_raw_refs_preserved(self):
        for case, refs in PAIRS.items():
            hook = Mock(return_value=(20, 35) if case == "pair-valid" else None)
            expected = "20% -> 35%" if case == "pair-valid" else "invalid references"
            self.assertEqual(play(Policies(disk_pair=hook), case), (expected,))
            hook.assert_called_once_with(HISTORY, (EDIT, NEW), refs)

    def test_invalid_pair_shape(self):
        for value in ((True, 35), (20,), (20, 101)):
            with self.assertRaises(ValueError):
                play(Policies(disk_pair=Mock(return_value=value)), "pair-valid")
