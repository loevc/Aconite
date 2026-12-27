from fractions import Fraction
from unittest import TestCase
from unittest.mock import Mock

from .calibration import CLOSED, FORECASTS, REVIEWS, Bin, Summary, play
from .runtime import Policies


class CalibrationTests(TestCase):
    def test_labels_go_to_scoring_only(self):
        f = Fraction
        policy = Policies(cohort=Mock(return_value=(0, 1, 2, 3)),
                          risk=Mock(side_effect=[("review", f(3))] * 2 + [("quota", f(2))] * 2),
                          selective=Mock(return_value=Summary(f(1, 2), f(0), 6)))
        self.assertEqual(play(policy, "review-careful")[-1], "coverage=1/2 error=0 loss=6")
        costs = REVIEWS["review-careful"]
        self.assertEqual([c.args for c in policy.risk.call_args_list],
                         [(f(4, 5), costs)] * 2 + [(f(1, 5), costs)] * 2)
        policy.selective.assert_called_once_with(
            (("review", True), ("review", False), ("quota", False), ("quota", False)), costs)

    def test_review_all_has_no_automatic_error_rate(self):
        policy = Policies(cohort=Mock(return_value=(0, 1, 2, 3)),
                          risk=Mock(return_value=("review", Fraction(1))),
                          selective=Mock(return_value=Summary(Fraction(0), None, 4)))
        self.assertEqual(play(policy, "review-all")[-1], "coverage=0 error=None loss=4")
        policy.selective.return_value = Summary(Fraction(0), Fraction(0), 4)
        with self.assertRaisesRegex(ValueError, "分母"):
            play(policy, "review-all")

    def test_grouping_can_reveal_opposite_errors(self):
        f = Fraction
        policy = Policies(cohort=Mock(return_value=(0, 2)),
                          buckets=Mock(side_effect=[(Bin(0, 2, f(1, 2), f(1, 2)),),
                                                    (Bin(0, 1, f(1, 5), f(0)), Bin(1, 1, f(4, 5), f(1)))]))
        self.assertEqual(play(policy, "bins-one")[-1], "weighted_gap=0")
        self.assertEqual(play(policy, "bins-two")[-1], "weighted_gap=1/5")
        policy.buckets.assert_called_with(((f(4, 5), True), (f(1, 5), False)), 2)

    def test_weighted_gap_uses_group_counts(self):
        f = Fraction
        policy = Policies(cohort=Mock(return_value=(0, 1, 2)),
                          buckets=Mock(return_value=(Bin(0, 1, f(1, 5), f(0)),
                                                     Bin(1, 2, f(4, 5), f(1, 2)))))
        self.assertEqual(play(policy, "bins-late")[-1], "weighted_gap=4/15")
        policy.buckets.return_value = ()
        with self.assertRaisesRegex(ValueError, "工单"):
            play(policy, "bins-late")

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
