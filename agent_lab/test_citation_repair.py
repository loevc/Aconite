import unittest
from unittest.mock import Mock

from .citation_repair import GOOD, GUESS, HIDDEN, Issue, STATUS_ONLY, WRONG, play, request_patch
from .tool_receipts import wire
from .runtime import Policies


class CitationRepairTests(unittest.TestCase):
    def test_model_only_sees_requested_visible_message(self):
        script = Mock(return_value=(HIDDEN,))
        issue = Issue("r2", "state")
        self.assertEqual(request_patch(STATUS_ONLY, (issue, Issue(None, "foreign")), script), (HIDDEN,))
        script.assert_called_once_with(wire((STATUS_ONLY[0],)), (issue,))

    def test_single_message_verification(self):
        hook = Mock(return_value=())
        verify = Mock(return_value=(HIDDEN,))
        policy = Policies(citation_issues=hook, verify_digest=verify)
        self.assertEqual(play(policy, "critique-good"), ("clean",))
        self.assertTrue(hook.call_args.args[2](STATUS_ONLY[0], HIDDEN))
        verify.assert_called_once_with((STATUS_ONLY[0],), (HIDDEN,))

    def test_feedback_blocks_unknown_keys_and_free_text(self):
        for item in (Issue("foreign", "missing"), Issue("r1", "secret"), Issue(None, "content")):
            policy = Policies(verify_digest=Mock(), citation_issues=Mock(return_value=(item,)))
            with self.assertRaisesRegex(ValueError, "固定错误码"):
                play(policy, "critique-mixed")

    def test_rejected_patch_is_not_rechecked(self):
        issue = (Issue("r2", "state"),)
        policy = Policies(verify_digest=Mock(), citation_issues=Mock(return_value=issue),
                          patch_citations=Mock(return_value=None))
        self.assertEqual(play(policy, "cite-overwrite"), ("patch-rejected",))
        policy.patch_citations.assert_called_once_with(("r2", "r1"), GUESS, issue, GOOD)
        self.assertEqual(policy.citation_issues.call_count, 1)

    def test_reinspect_after_merge(self):
        policy = Policies(verify_digest=Mock(), citation_issues=Mock(side_effect=[(Issue("r2", "state"),), ()]),
                          patch_citations=Mock(return_value=GOOD))
        self.assertEqual(play(policy, "cite-fix"), ("issues=1 remaining=0",))
        self.assertEqual(policy.citation_issues.call_args.args[:2], (STATUS_ONLY, GOOD))

    def test_last_attempt_still_reaches_full_verification(self):
        initial = (Issue("r2", "missing"), Issue("r1", "missing"))
        remaining = (Issue("r1", "content"),)
        policy = Policies(verify_digest=Mock(return_value=GOOD),
                          citation_issues=Mock(side_effect=[initial, remaining, ()]),
                          patch_citations=Mock(side_effect=[(HIDDEN, WRONG), GOOD]),
                          repair_action=Mock(side_effect=["retry", "retry", "publish"]))
        lines = play(policy, "revise-twice")
        self.assertEqual(lines[-2:], ("r2 omitted", "r1 运行中"))
        policy.verify_digest.assert_called_once_with(STATUS_ONLY, GOOD)
        self.assertEqual([c.args for c in policy.repair_action.call_args_list],
                         [(None, initial, 2), (initial, remaining, 1), (remaining, (), 0)])

    def test_rejected_patch_never_reaches_output(self):
        policy = Policies(verify_digest=Mock(), citation_issues=Mock(return_value=(Issue("r2", "state"),)),
                          patch_citations=Mock(return_value=None), repair_action=Mock(return_value="retry"))
        lines = play(policy, "revise-reject")
        self.assertEqual(lines[-3:], ("requests=1 patch-rejected", "r2 正文未提供", "r1 运行中"))
        policy.verify_digest.assert_not_called()

    def test_local_cleanup_costs_no_model_calls(self):
        policy = Policies(verify_digest=Mock(return_value=GOOD), patch_citations=Mock(return_value=GOOD),
                          citation_issues=Mock(side_effect=[(Issue(None, "foreign"),), ()]),
                          repair_action=Mock(side_effect=["strip", "publish"]))
        self.assertIn("requests=0 issues=0 action=publish", play(policy, "revise-local"))
        self.assertEqual(policy.patch_citations.call_args.args[-1], ())

    def test_no_publish_or_retry_past_guard(self):
        for action in ("publish", "retry"):
            policy = Policies(verify_digest=Mock(return_value=None), repair_action=Mock(return_value=action),
                              citation_issues=Mock(return_value=(Issue("r1", "content"),)))
            with self.assertRaises(ValueError):
                play(policy, "revise-clean")
