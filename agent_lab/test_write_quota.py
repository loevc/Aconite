import unittest
from unittest.mock import Mock

from .runtime import Policies
from .write_quota import COPY, SCOPE, START, Space, play


class QuotaTests(unittest.TestCase):
    def test_uses_authorized_volume_order(self):
        self.assertEqual(SCOPE, ("a", "b", "d", "e"))
        self.assertIn("skip", play(Policies(), "quota-demo")[-1])

    def test_exact_quota_exhaustion_is_a_valid_state(self):
        hook = Mock(return_value=Space((0, 0, 3, 3), 0))
        self.assertEqual(play(Policies(reserve_write=hook), "quota-copy"), ("free=(0, 0, 3, 3) quota=0",))
        hook.assert_called_once_with(SCOPE, START, COPY)

    def test_short_quota_returns_no_partial_result(self):
        self.assertEqual(play(Policies(reserve_write=Mock(return_value=None)), "quota-short"), ("infeasible",))
