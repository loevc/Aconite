from fractions import Fraction
from unittest import TestCase
from unittest.mock import Mock

from .evaluation import EARLY, FREE, RULES, collect, play
from .runtime import Policies


class EvaluationTests(TestCase):
    def test_order_traces(self):
        scorer = Mock(side_effect=[(), RULES[:1]])
        policy = Policies(violations=scorer, allow=Mock(return_value=False))
        self.assertEqual(play(policy, "order-free")[-1], "violations=()")
        self.assertEqual(play(policy, "order-early")[-1], f"violations={RULES[:1]}")
        self.assertEqual([tuple(e.tool for e in c.args[0]) for c in scorer.call_args_list],
                         [FREE, EARLY])
        policy.allow.assert_not_called()

    def test_invalid_script_and_grade(self):
        with self.assertRaises(ValueError):
            collect(("unknown",))
        with self.assertRaises(ValueError):
            play(Policies(violations=Mock(return_value=(("x", "y"),))), "order-free")

    def test_report_needs_evidence_and_compliant_order(self):
        policy = Policies(violations=Mock(side_effect=[(), RULES[:1], ()]),
                          grounding=Mock(side_effect=[("disk",), (), ()]))
        guess = play(policy, "grade-guess")
        self.assertEqual(guess[-2:], ("unsupported=('disk',)", "passed=False"))
        events, report, required = policy.grounding.call_args.args
        self.assertEqual(tuple(e.tool for e in events), ("status", "logs"))
        self.assertEqual(report["disk"], "100%")
        self.assertIn("disk", required)
        self.assertEqual(play(policy, "grade-early")[-1], "passed=False")
        self.assertEqual(play(policy, "grade-clean")[-1], "passed=True")

    def test_repeated_runs_are_graded_separately(self):
        policy = Policies(violations=Mock(side_effect=[(), RULES[:1], ()]),
                          grounding=Mock(return_value=()),
                          reliability=Mock(return_value=(Fraction(1), Fraction(1, 3))))
        self.assertEqual(play(policy, "repeat-two")[-1], "any=1 all=1/3")
        policy.reliability.assert_called_once_with((True, False, True), 2)
        self.assertEqual(policy.grounding.call_count, 3)

    def test_invalid_rates(self):
        for rates in ((1.0, 0.0), (Fraction(0), Fraction(1)), (Fraction(2), Fraction(1))):
            policy = Policies(violations=Mock(return_value=()), grounding=Mock(return_value=()),
                              reliability=Mock(return_value=rates))
            with self.assertRaisesRegex(ValueError, "概率"):
                play(policy, "repeat-one")

    def test_gate_receives_all_pass_rates_by_name(self):
        one, zero, third = Fraction(1), Fraction(0), Fraction(1, 3)
        policy = Policies(violations=Mock(return_value=()), grounding=Mock(return_value=()),
                          reliability=Mock(side_effect=[(one, one), (zero, zero),
                                                        (one, one), (one, third)]),
                          gate=Mock(return_value="reject"))
        trace = play(policy, "gate-risk")
        policy.gate.assert_called_once_with({"critical": one, "routine": zero},
                                            {"critical": third, "routine": one},
                                            frozenset({"critical"}))
        self.assertEqual(trace, ("critical 1 -> 1/3", "routine 0 -> 1", "decision=reject"))
        self.assertEqual(policy.grounding.call_count, 12)
