from fractions import Fraction
from unittest import TestCase
from unittest.mock import Mock

from .runtime import Policies
from .uncertainty import DISK, LOSSES, consider, play


class UncertaintyTests(TestCase):
    def test_prospective_risk_does_not_require_reading_the_probe(self):
        f = Fraction
        for check, signal, expected in ((False, True, "storage"), (True, False, "review"),
                                         (True, True, "storage")):
            policy = Policies(posterior=Mock(side_effect=[f(36, 37), f(4, 13)]),
                              risk=Mock(side_effect=[("storage", f(2)), ("storage", f(10, 37)),
                                                     ("review", f(3))]),
                              worth=Mock(return_value=check))
            read = Mock(return_value=signal)
            trace = consider(policy, f(4, 5), 1, read)
            policy.worth.assert_called_once_with(f(2), 1, ((f(37, 50), f(10, 37)), (f(13, 50), f(3))))
            self.assertEqual(read.call_count, int(check))
            self.assertIn(f"action={expected}", trace[-1])

    def test_invalid_purchase_never_reads(self):
        policy = Policies(posterior=Mock(return_value=Fraction(1, 2)),
                          risk=Mock(return_value=("review", Fraction(3))), worth=Mock(return_value=1))
        read = Mock()
        with self.assertRaisesRegex(ValueError, "布尔"):
            consider(policy, Fraction(1, 2), 1, read)
        read.assert_not_called()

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
