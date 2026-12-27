"""检查人工介入场景的可信输入和执行边界。"""

import json
import unittest
from unittest.mock import Mock

from .approval import Proposal, Source, classify, play
from .runtime import Event, Policies


class ApprovalTest(unittest.TestCase):
    def test_waiting_for_independent_votes_never_resumes(self):
        policy = Policies(route=Mock(return_value="pause"), match=Mock(return_value=True),
                          quorum=Mock(return_value="wait"), verdict=Mock())
        self.assertEqual(play(policy, "self-vote")[-1], "继续等待，未恢复")
        key, owner, _, votes, required = policy.quorum.call_args.args
        self.assertEqual({v.ticket_id for v in votes}, {key})
        self.assertEqual(votes[0], votes[1])
        self.assertEqual(votes[-1].actor, owner)
        self.assertEqual(required, 2)
        policy.verdict.assert_not_called()

    def test_quorum_is_forwarded_as_one_decision(self):
        for case, outcome, verdict in (("two-person", "approve", "resume"), ("veto", "veto", "cancel")):
            policy = Policies(route=Mock(return_value="pause"), match=Mock(return_value=True),
                              quorum=Mock(return_value=outcome), verdict=Mock(return_value=verdict))
            play(policy, case)
            policy.verdict.assert_called_once()
            decision = policy.verdict.call_args.args[2]
            self.assertIs(decision.approved, outcome == "approve")
            self.assertEqual(decision.ticket.id, policy.quorum.call_args.args[0])

    def test_consumption_and_delivery_share_rollback_boundary(self):
        for case, snapshots in (("once", [0, 1]), ("review-rollback", [0, 0])):
            observed = []

            def probe(db, ticket, now):
                self.assertTrue(db.in_transaction)
                observed.append(db.execute("SELECT used FROM reviews").fetchone()[0])
                if len(observed) == 2 and case == "once":
                    return False
                db.execute("UPDATE reviews SET used=1")
                return True

            def enqueue(db, item):
                self.assertTrue(db.in_transaction)
                self.assertEqual((item.ticket, item.version, item.refs), ("DB-7", 2, (1, 2, 3)))
                self.assertEqual(item.body, "stopped，no space，100%")
                db.execute("INSERT INTO reports VALUES ('DB-7',2,'fixture','[]')")
                db.execute("INSERT INTO outbox(ticket,version) VALUES ('DB-7',2)")

            policy = Policies(route=Mock(return_value="pause"), match=Mock(return_value=True),
                              verdict=Mock(return_value="resume"), consume=probe, enqueue=enqueue)
            lines = play(policy, case)
            self.assertEqual(observed, snapshots)
            self.assertEqual(lines[-1], "消费标记 1，待投递 1")

    def test_invalid_snapshot_never_reaches_outbox(self):
        policy = Policies(route=Mock(return_value="pause"), match=Mock(return_value=False),
                          consume=Mock(), enqueue=Mock())
        play(policy, "once")
        policy.consume.assert_not_called()
        policy.enqueue.assert_not_called()

    def test_approved_and_declined_transitions(self):
        for case, verdict, phase in (("approve", "resume", "running"), ("decline", "cancel", "cancelled")):
            policy = Policies(route=Mock(return_value="pause"), match=Mock(return_value=True),
                              verdict=Mock(return_value=verdict))
            self.assertEqual(play(policy, case)[-1], f"工单 {phase}，版本 3")

    def test_identity_checked_before_policy(self):
        policy = Policies(route=Mock(return_value="pause"), match=Mock(return_value=True), verdict=Mock())
        self.assertEqual(play(policy, "wrong-reviewer")[-1], "审批身份不符")
        policy.verdict.assert_not_called()

    def test_unconditional_resume_still_faces_runtime_checks(self):
        for case in ("review-stale", "approval-expired", "review-revoked"):
            policy = Policies(route=Mock(return_value="pause"), match=Mock(return_value=True),
                              verdict=Mock(return_value="resume"))
            with self.subTest(case=case), self.assertRaisesRegex(ValueError, "运行时拒绝"):
                play(policy, case)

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
