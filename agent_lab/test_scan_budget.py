import unittest
from unittest.mock import Mock

from .runtime import Policies
from .scan_budget import BASE, play


class ScanBudgetTests(unittest.TestCase):
    def test_spending_survives_without_position_change(self):
        self.assertEqual(play(Policies(), "debit-demo"), ("next=2 charged=(('a', 2),)",))

    def test_duplicate_attempt_reopens_database(self):
        hook = Mock(return_value=False)
        lines = play(Policies(debit_scan=hook), "debit-repeat")
        self.assertEqual(len(lines), 3)
        self.assertEqual([call.args[1:] for call in hook.call_args_list], [(BASE, t, 2) for t in "aab"])
        self.assertEqual(len({id(call.args[0]) for call in hook.call_args_list}), 3)
