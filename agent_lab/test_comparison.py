from unittest import TestCase
from unittest.mock import Mock

from .comparison import HISTORY, PAIRS, play
from .consistency import EDIT, NEW
from .runtime import Policies


class ComparisonTests(TestCase):
    def test_demo_rows_match_citations(self):
        lines = play(Policies(), "pair-demo")
        self.assertEqual(lines[2], "[3] boot1/8 disk=20%")
        self.assertEqual(lines[5], "[6] boot2/7 disk=35%")
        self.assertEqual(len(lines), 8)

    def test_raw_refs_preserved(self):
        for case, refs in PAIRS.items():
            hook = Mock(return_value=(20, 35) if case == "pair-valid" else None)
            expected = "20% -> 35%" if case == "pair-valid" else "invalid references"
            self.assertEqual(play(Policies(disk_pair=hook), case), (expected,))
            hook.assert_called_once_with(HISTORY, (EDIT, NEW), refs)

    def test_invalid_pair_shape(self):
        for value in ((True, 35), (20,), (20, 101)):
            with self.assertRaises(ValueError):
                play(Policies(disk_pair=Mock(return_value=value)), "pair-valid")
