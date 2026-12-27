from fractions import Fraction
from unittest import TestCase
from unittest.mock import Mock

from .runtime import Policies
from .uncertainty import DISK, LOSSES, play


class UncertaintyTests(TestCase):
    def test_same_belief_different_costs(self):
        for case, action, points in (("risk-normal", "storage", 2), ("risk-cautious", "review", 3),
                                     ("risk-tie", "review", 3)):
            policy = Policies(posterior=Mock(return_value=Fraction(4, 5)),
                              risk=Mock(return_value=(action, Fraction(points))))
            self.assertEqual(play(policy, case)[-1], f"action={action} loss={points}")
            policy.risk.assert_called_once_with(Fraction(4, 5), LOSSES[case])

    def test_reject_negative_loss(self):
        policy = Policies(posterior=Mock(return_value=Fraction(1, 2)),
                          risk=Mock(return_value=("quota", Fraction(-1))))
        with self.assertRaisesRegex(ValueError, "风险"):
            play(policy, "risk-normal")

    def test_prior_and_signal(self):
        for case, prior, signal, belief in (
            ("belief-full", Fraction(1, 2), True, Fraction(4, 5)),
            ("belief-clear", Fraction(1, 2), False, Fraction(1, 5)),
            ("belief-rare", Fraction(1, 10), True, Fraction(4, 13)),
        ):
            policy = Policies(posterior=Mock(return_value=belief))
            self.assertEqual(play(policy, case)[-1], f"storage={belief} quota={1 - belief}")
            policy.posterior.assert_called_once_with(prior, DISK, signal)

    def test_invalid_probability(self):
        for bad in (0.5, Fraction(-1), Fraction(3, 2)):
            with self.assertRaisesRegex(ValueError, "概率"):
                play(Policies(posterior=Mock(return_value=bad)), "belief-full")
