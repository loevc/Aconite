import unittest
from unittest.mock import Mock

from .citation_repair import GOOD, GUESS, HIDDEN, Issue, STATUS_ONLY, play
from .runtime import Policies


class CitationRepairTests(unittest.TestCase):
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
