from unittest import TestCase
from unittest.mock import Mock, patch

from .comparison import BAD, CAUSE, DRAFTS, Change, Draft
from .mutations import BASE, BASELINE, GOLD, ORDERS, TRIALS, play
from .runtime import Policies


class MutationTests(TestCase):
    def test_probe_detects_injected_change_after_real_review(self):
        seeds = [Draft((4, 1), "points", 15), Draft((1, 3), "points", 15)]
        cases = [
            (Draft((1, 4), "points", 15), Draft((4, 1), "points", 15, "restart"),
             Draft((4, 1), "unknown", 15), Draft((4, 1), "points", 16)),
            (Draft((3, 1), "points", 15), Draft((1, 3), "points", 15, "restart"),
             Draft((1, 3), "unknown", 15), Draft((1, 3), "points", 16)),
        ]

        def scripted(layouts, keys, evaluate):
            results = [evaluate(name, key) for name in layouts for key in keys]
            self.assertEqual(results, [*GOLD.values(), "ok", "ok", "cause", "metric", "amount"])
            return ("swap",)

        clean = dict(original="pass", swap="pass", reason="fix", unit="pass", offset="fix")
        policy = Policies(remap_refs=Mock(side_effect=seeds), mutants=Mock(side_effect=cases),
                          disk_pair=Mock(side_effect=[(20, 35), None, *[(20, 35)] * 3] * 2),
                          measure_change=Mock(return_value=Change(15, 750)),
                          check_draft=Mock(side_effect=list(GOLD.values()) * 2), order_probe=scripted,
                          transitions=Mock(side_effect=[clean, {**clean, "swap": "regression"}]))
        lines = play(policy, "probe-fault")
        self.assertIn("swap=pass", lines[0])
        self.assertIn("swap=regression", lines[1])
        self.assertEqual(policy.measure_change.call_count, 8)
        self.assertEqual(lines[-1], "unstable=swap")
        self.assertEqual(policy.disk_pair.call_count, 10)
        self.assertEqual(policy.disk_pair.call_args_list[0].args[0][0].event.value, "35%")
        self.assertEqual(policy.disk_pair.call_args_list[5].args[0][0].event.value, "20%")
        self.assertEqual(policy.transitions.call_args_list[0].args[2], GOLD)
        self.assertEqual(policy.transitions.call_args_list[1].args[2], {**GOLD, "swap": "ok"})

    def test_reject_incomplete_probe(self):
        policy = Policies(remap_refs=Mock(return_value=BASE), order_probe=Mock(return_value=()))
        with patch("agent_lab.mutations.variants", return_value=(BASE,) * 4):
            with self.assertRaisesRegex(ValueError, "全部组合"):
                play(policy, "probe-live")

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
