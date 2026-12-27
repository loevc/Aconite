from unittest import TestCase
from unittest.mock import Mock

from .comparison import BAD, CAUSE, DRAFTS, Draft
from .mutations import BASE, BASELINE, GOLD, ORDERS, TRIALS, play
from .runtime import Policies


class MutationTests(TestCase):
    def test_trade_keeps_total_but_changes_identity(self):
        changes = dict(original="pass", swap="regression", reason="fix", unit="pass", offset="miss")
        hook = Mock(return_value=changes)
        lines = play(Policies(transitions=hook), "trial-trade")
        hook.assert_called_once_with(GOLD, BASELINE, TRIALS["trial-trade"])
        self.assertEqual(lines[1:3], ("swap=regression", "reason=fix"))
        for results in (BASELINE, TRIALS["trial-trade"]):
            self.assertEqual(sum(results[k] == v for k, v in GOLD.items()), 3)

    def test_partial_comparison_is_rejected(self):
        with self.assertRaises(ValueError):
            play(Policies(transitions=Mock(return_value={"original": "pass"})), "trial-clean")

    def test_only_changed_fields_are_printed(self):
        drafts = (Draft((6, 3), "points", 15), CAUSE, Draft((3, 6), "unknown", 15),
                  Draft((3, 6), "points", 16))
        hook = Mock(return_value=drafts)
        self.assertEqual(play(Policies(mutants=hook), "mutate-points"),
                         ("refs=(6, 3)", "cause=restart", "metric=unknown", "amount=16"))
        hook.assert_called_once_with(BASE)

    def test_reject_multiple_simultaneous_edits(self):
        for draft in (DRAFTS["draft-reversed"], BAD, BASE):
            with self.assertRaisesRegex(ValueError, "refs"):
                play(Policies(mutants=Mock(return_value=(draft,) * 4)), "mutate-points")

    def test_display_resolves_new_positions(self):
        for case, refs in (("permute-mix", (1, 3)), ("permute-reverse", (4, 1))):
            hook = Mock(return_value=Draft(refs, "points", 15))
            self.assertEqual(play(Policies(remap_refs=hook), case),
                             (f"[{refs[0]}] disk=20%", f"[{refs[1]}] disk=35%"))
            hook.assert_called_once_with(BASE, ORDERS[case])

    def test_invalid_positions_do_not_index_from_end(self):
        for refs in ((0, 1), (-1, 1), (1, 7), (True, 2)):
            with self.assertRaises(ValueError):
                play(Policies(remap_refs=Mock(return_value=Draft(refs, "points", 15))), "permute-mix")
