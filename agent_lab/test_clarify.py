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

    def test_questions_only_offer_remaining_values(self):
        tied = OPTIONS[:2] + OPTIONS[3:]
        policy = Policies(narrow=Mock(side_effect=[OPTIONS, tied]),
                          question=Mock(side_effect=["tool", "service"]))
        self.assertEqual(play(policy, "ask-first")[-1], "ask=tool [status, logs, disk]")
        policy.narrow.assert_called_with(OPTIONS, {})
        self.assertEqual(play(policy, "ask-tie")[-1], "ask=service [api, worker]")
        policy.question.assert_called_with(tied, ("service", "tool"))

    def test_invalid_prompt(self):
        for field in ("service", "region"):
            with self.assertRaises(ValueError):
                play(Policies(narrow=Mock(return_value=OPTIONS[:3]),
                              question=Mock(return_value=field)), "ask-first")
