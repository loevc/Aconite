import unittest
from fractions import Fraction as F
from unittest.mock import Mock, patch

from .repair_bench import BASE, NEXT, RUNS, Delta, Effect, Sensitivity, play, replay
from .citation_repair import GOOD, HIDDEN, Issue, WRONG
from .runtime import Policies


class BenchTests(unittest.TestCase):
    def test_demo_keeps_both_streams_in_original_order(self):
        lines = play(Policies(), "trials-demo")
        self.assertEqual(len(lines), 8)
        self.assertTrue(lines[0].startswith("base b/1"))
        self.assertTrue(lines[4].startswith("next c/1"))

    def test_pass_duplicates_to_student_policy(self):
        hook = Mock(return_value=((BASE[0], NEXT[2]),))
        lines = play(Policies(pair_trials=hook), "trials-repeat")
        hook.assert_called_once_with(*RUNS["trials-repeat"])
        self.assertEqual(lines, ("b/1 published=False->False calls=1->2",))

    def test_effect_preserves_exact_fractions(self):
        pairs = ((BASE[0], NEXT[2]),)
        effect = Effect(Delta(F(1, 2), F(3, 4)), Delta(F(1, 3), F(2, 3)), ())
        policy = Policies(pair_trials=Mock(return_value=pairs), replay_effect=Mock(return_value=effect))
        self.assertEqual(play(policy, "effect-mixed"),
                         ("replay published=1/2 requests=3/4", "ticket published=1/3 requests=2/3"))
        policy.pair_trials.assert_called_once_with(BASE, NEXT)
        policy.replay_effect.assert_called_once_with(pairs)

    def test_invalid_pairing_stops_scoring(self):
        policy = Policies(pair_trials=Mock(side_effect=ValueError("drift")), replay_effect=Mock())
        with self.assertRaisesRegex(ValueError, "drift"):
            play(policy, "effect-regress")
        policy.replay_effect.assert_not_called()

    def test_exact_cost_and_tied_omissions(self):
        tickets = (("a", Delta(F(1), F(1))), ("b", Delta(F(1), F(1))), ("c", Delta(F(0), F(0))))
        delta = Delta(F(2, 3), F(2, 3))
        hook = Mock(return_value=Sensitivity(F(1, 2), F(3, 8), ("a", "b"), True))
        policy = Policies(pair_trials=Mock(), replay_effect=Mock(return_value=Effect(delta, delta, tickets)),
                          repair_sensitivity=hook)
        self.assertEqual(play(policy, "sensitivity-wide"),
                         ("tickets=3 price=1/4 overall=1/2", "worst=3/8 omitted=a,b robust=True"))
        hook.assert_called_once_with(tickets, F(1, 4))

    def test_measure_terminal_events_from_real_repair_loop(self):
        missing = (Issue("r2", "missing"), Issue("r1", "missing"))
        wrong = (Issue("r1", "content"),)
        policy = Policies(verify_digest=Mock(return_value=GOOD),
                          citation_issues=Mock(side_effect=[missing, wrong, (), wrong, wrong, (),
                                                          (Issue(None, "foreign"),), (), (Issue("r2", "state"),)]),
                          patch_citations=Mock(side_effect=[(HIDDEN, WRONG), GOOD, (HIDDEN, WRONG), GOOD, None]),
                          repair_action=Mock(side_effect=["retry", "retry", "publish", "retry", "fallback",
                                                         "publish", "strip", "publish", "retry"]))
        rows = replay(policy, 2)
        self.assertEqual([(r.published, r.requests) for r in rows],
                         [(True, 2), (False, 1), (True, 0), (True, 0), (False, 1)])
        self.assertEqual([r.ticket for r in rows], list("abccd"))

    def test_budget_comparison_changes_only_limit(self):
        def record(policy, draft, budget, scripts, *, observe):
            observe(False, 0)

        with patch("agent_lab.repair_bench.repair", side_effect=record) as loop:
            policy = Policies()
            baseline = replay(policy, 1)
            candidate = replay(policy, 2)
        self.assertEqual(baseline, candidate)
        self.assertEqual(loop.call_count, 10)
        for first, second in zip(loop.call_args_list[:5], loop.call_args_list[5:]):
            self.assertEqual((first.args[2], second.args[2]), (1, 2))
            self.assertEqual(first.args[1::2], second.args[1::2])
