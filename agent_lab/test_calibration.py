from fractions import Fraction
from unittest import TestCase
from unittest.mock import Mock

from .calibration import CLOSED, FORECASTS, play
from .runtime import Policies


class CalibrationTests(TestCase):
    def test_benchmark_uses_same_tickets(self):
        f = Fraction
        policy = Policies(cohort=Mock(return_value=(0, 1, 2, 3)),
                          brier=Mock(side_effect=[f(19, 100), f(1, 4)]))
        self.assertEqual(play(policy, "score-day10")[-2:], ("agent=19/100", "baseline=1/4"))
        rows, baseline = (call.args[0] for call in policy.brier.call_args_list)
        self.assertEqual(rows, ((f(4, 5), True), (f(4, 5), False), (f(1, 5), False), (f(1, 5), False)))
        self.assertEqual(baseline, tuple((f(1, 2), truth) for _, truth in rows))

    def test_no_labels_no_score(self):
        policy = Policies(cohort=Mock(return_value=()), brier=Mock(return_value=None))
        self.assertEqual(play(policy, "score-day2")[-2:], ("agent=unscored", "baseline=unscored"))
        policy.brier.return_value = Fraction(0)
        with self.assertRaises(ValueError):
            play(policy, "score-day2")

    def test_cutoffs(self):
        policy = Policies(cohort=Mock(side_effect=[(0, 2), (0, 1, 2, 3)]))
        self.assertEqual(play(policy, "cohort-early")[-1], "tickets=a,c")
        policy.cohort.assert_called_with(FORECASTS, CLOSED, 5)
        self.assertEqual(play(policy, "cohort-late")[-1], "tickets=a,b,c,d")
        policy.cohort.assert_called_with(FORECASTS, CLOSED, 10)

    def test_invalid_sample_cannot_reach_scoring(self):
        for indices in ((1,), (5,), (6,), (0, 0), (-1,), (True,)):
            with self.assertRaises(ValueError):
                play(Policies(cohort=Mock(return_value=indices)), "cohort-early")
        with self.assertRaises(ValueError):
            play(Policies(cohort=Mock(return_value=(1, 4))), "cohort-late")
