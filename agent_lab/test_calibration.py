from unittest import TestCase
from unittest.mock import Mock

from .calibration import CLOSED, FORECASTS, play
from .runtime import Policies


class CalibrationTests(TestCase):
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
