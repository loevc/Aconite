"""检查人工介入场景的可信输入和执行边界。"""

import json
import unittest
from unittest.mock import Mock

from .approval import Proposal, Source, classify, play
from .runtime import Event, Policies


class ApprovalTest(unittest.TestCase):
    def test_candidate_changes_do_not_mutate_saved_payload(self):
        for case, field in (("edited", "body"), ("retarget", "destination")):
            policy = Policies(route=Mock(return_value="pause"), match=Mock(return_value=False))
            lines = play(policy, case)
            ticket, candidate = policy.match.call_args.args
            self.assertEqual((ticket.key, ticket.version), ("DB-7", 2))
            self.assertNotEqual(json.loads(ticket.payload)[field], candidate[field])
            self.assertEqual(lines[-1], "操作已变更，拒绝恢复")
            self.assertNotIn("no space", str(lines))

    def test_denied_route_never_reaches_pause(self):
        policy = Policies(route=Mock(return_value="deny"), match=Mock())
        play(policy, "snapshot")
        policy.match.assert_not_called()

    def test_route_only_receives_metadata(self):
        policy = Policies(route=Mock(return_value="pause"))
        lines = play(policy, "review-logs")
        policy.route.assert_called_once_with(Proposal("local", (1, 2, 3)), (
            Source(1, "public"), Source(2, "restricted"), Source(3, "public")))
        self.assertNotIn("no space", str(lines))

    def test_unknown_tool_has_no_default_visibility(self):
        self.assertEqual(classify((Event("other", "x"),)), (Source(1, "unknown"),))

    def test_unknown_route_is_not_permission(self):
        with self.assertRaises(ValueError):
            play(Policies(route=Mock(return_value=True)), "outside")
