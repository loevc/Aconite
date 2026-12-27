import unittest
from fractions import Fraction
from unittest.mock import Mock

from .answer_run import ROOM, play
from .repair_bench import Sensitivity
from .runtime import Policies


def budget_policy(count, robust=True):
    evidence = Sensitivity(Fraction(1, 2), Fraction(3, 8) if robust else Fraction(0), ("a",), robust)
    return Policies(pair_trials=Mock(), replay_effect=Mock(), repair_sensitivity=Mock(return_value=evidence),
                    repair_allowance=Mock(return_value=count))


class AnswerRunTests(unittest.TestCase):
    def test_actual_cost_is_separate_from_evaluation_price(self):
        policy = budget_policy(2)
        self.assertEqual(play(policy, "allowance-wide"), ("max_revisions=2",))
        policy.repair_allowance.assert_called_once_with(policy.repair_sensitivity.return_value, ROOM)
        self.assertEqual(policy.repair_sensitivity.call_args.args[1], Fraction(1, 4))

    def test_runtime_rejects_unfunded_attempts(self):
        for scenario, count in (("short", 2), ("low", 1), ("stop", 0), ("wide", True), ("thin", 2)):
            with self.assertRaisesRegex(ValueError, "额度"):
                play(budget_policy(count, scenario != "thin"), f"allowance-{scenario}")
