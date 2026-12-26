from unittest import TestCase
from unittest.mock import Mock

from .runtime import Policies
from .timeline import HISTORY, play


class TimelineTests(TestCase):
    def test_cutoffs(self):
        lookup = Mock(side_effect=[("s1",), ("s1", "s2")])
        policy = Policies(asof=lookup)
        self.assertEqual(play(policy, "as-known")[-1], "visible=s1")
        lookup.assert_called_with(HISTORY, 10, 10)
        self.assertEqual(play(policy, "late-event")[-1], "visible=s1,s2")
        lookup.assert_called_with(HISTORY, 10, 14)

    def test_bad_history(self):
        for keys in (("s3",), ("s2",), ("other",), ("s1", "s1"), ["s1"]):
            with self.assertRaises(ValueError):
                play(Policies(asof=Mock(return_value=keys)), "as-known")
