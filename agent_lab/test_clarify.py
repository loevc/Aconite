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

    def test_revised_filter_can_restore_choices(self):
        first = {"tool": frozenset({"logs"})}
        second = {"service": frozenset({"worker"})}
        policy = Policies(revise=Mock(side_effect=[first, second]),
                          narrow=Mock(side_effect=[OPTIONS[1::3], OPTIONS[3:]]),
                          question=Mock(side_effect=["service", "tool"]))
        trace = play(policy, "edit-clear")
        self.assertEqual(policy.revise.call_args.args[0], first)
        policy.narrow.assert_called_with(OPTIONS, second)
        self.assertIn("worker/status,worker/logs ask=tool", trace[-1])

    def test_cancellation_stops_before_next_prompt(self):
        policy = Policies(revise=Mock(side_effect=[{"tool": frozenset({"logs"})}, None]),
                          narrow=Mock(return_value=OPTIONS[1::3]), question=Mock(return_value="service"))
        self.assertEqual(play(policy, "edit-stop")[-1], "turn=2 cancelled")
        policy.question.assert_called_once()
        policy.revise = Mock(side_effect=[{}, {}])
        with self.assertRaisesRegex(ValueError, "取消"):
            play(policy, "edit-stop")
