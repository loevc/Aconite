from unittest import TestCase
from unittest.mock import Mock, patch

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

    def test_budget_and_live_dispatch(self):
        logs = {"tool": frozenset({"logs"})}
        policy = Policies(narrow=Mock(side_effect=[OPTIONS, OPTIONS[1::3], OPTIONS[-1:]]),
                          question=Mock(side_effect=["tool", "service", None]),
                          revise=Mock(side_effect=[logs, dict(logs, service=frozenset({"worker"}))]),
                          clarify=Mock(side_effect=["ask", "ask", "execute"]))
        self.assertEqual(play(policy, "clarify-run")[-1], "live=worker/logs no space")
        self.assertEqual([c.args for c in policy.clarify.call_args_list],
                         [(5, "tool", 2), (2, "service", 1), (1, None, 0)])

    @patch("agent_lab.clarify.run")
    def test_no_tool_for_ambiguous_or_cancelled_request(self, execute):
        for action in ("stop", "execute", "ask"):
            policy = Policies(narrow=Mock(return_value=OPTIONS), question=Mock(return_value="tool"),
                              revise=Mock(return_value={}), clarify=Mock(side_effect=["ask", action]))
            if action == "stop":
                self.assertIn("action=stop", play(policy, "clarify-limit")[-1])
            else:
                with self.assertRaises(ValueError):
                    play(policy, "clarify-limit")
        policy = Policies(narrow=Mock(return_value=OPTIONS), question=Mock(return_value="tool"),
                          revise=Mock(side_effect=[{}, None]), clarify=Mock(return_value="ask"))
        self.assertEqual(play(policy, "clarify-cancel")[-1], "cancelled")
        execute.assert_not_called()

    @patch("agent_lab.clarify.run")
    def test_conflicting_request_cannot_switch_service(self, execute):
        filters = {"service": frozenset({"worker"}), "tool": frozenset({"disk"})}
        policy = Policies(narrow=Mock(side_effect=[OPTIONS, ()]),
                          question=Mock(side_effect=["tool", None]),
                          revise=Mock(return_value=filters),
                          clarify=Mock(side_effect=["ask", "conflict"]))
        self.assertIn("action=conflict", play(policy, "clarify-conflict")[-1])
        policy.narrow = Mock(side_effect=[OPTIONS, OPTIONS[2:3]])
        policy.question = Mock(side_effect=["tool", None])
        policy.clarify = Mock(side_effect=["ask", "execute"])
        with self.assertRaisesRegex(ValueError, "不符"):
            play(policy, "clarify-conflict")
        execute.assert_not_called()
