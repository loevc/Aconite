import unittest
from unittest.mock import Mock

from .archive_review import ALL, LOGS, YES, play
from .partial_logs import HISTORY
from .runtime import Policies


class ArchiveTests(unittest.TestCase):
    def test_requests_match_original_counts(self):
        for count, attempts in HISTORY:
            self.assertEqual(list(LOGS.values()).count(attempts), count)
        self.assertEqual(len(LOGS), 10)

    def test_demo_requires_no_policy(self):
        self.assertIn("r9 direct=timeout mirror=ok", play(Policies(), "archive-demo"))

    def test_request_ids_survive_group_expansion(self):
        hook = Mock(return_value=None)
        policy = Policies(compatible_states=Mock(return_value=(ALL,)), narrow_states=hook)
        self.assertEqual(play(policy, "archive-one"), ("conflict",))
        hook.assert_called_once_with(dict.fromkeys(LOGS, (ALL,)), ALL, (YES,))
