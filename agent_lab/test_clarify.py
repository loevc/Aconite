from unittest import TestCase
from unittest.mock import Mock

from .clarify import OPTIONS, Option, play
from .runtime import Policies


class ClarificationTests(TestCase):
    def test_offered_choices(self):
        policy = Policies(narrow=Mock(side_effect=[OPTIONS[:3], ()]))
        self.assertEqual(play(policy, "intent-many"), ("choices=api/status,api/logs,api/disk",))
        policy.narrow.assert_called_with(OPTIONS, {"service": frozenset({"api"})})
        self.assertEqual(play(policy, "intent-empty"), ("choices=",))

    def test_invalid_options(self):
        for rows in ((Option("worker", "disk"),), OPTIONS[:1] * 2, []):
            with self.assertRaises(ValueError):
                play(Policies(narrow=Mock(return_value=rows)), "intent-many")
