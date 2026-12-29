import unittest
from unittest.mock import Mock

from .runtime import Policies
from .usage_ledger import OWNER, BalanceIssue
from .usage_report import ReportItem, UsageReport, disclose_scene


class UsageReportTests(unittest.TestCase):
    def test_shared_page_does_not_signal_hidden_rows(self):
        visible = UsageReport((ReportItem("final_hold", "gen-7", None),), False)
        share = Mock(side_effect=[visible, visible, UsageReport((), False)])
        self.assertTrue(disclose_scene(Policies(disclose_usage=share), "trace-disclose-hidden"))
        first, second, denied = share.call_args_list
        self.assertEqual(first.args[1], (second.args[1][2],))
        self.assertNotEqual(denied.args[2][1].owner, OWNER)
        wrong = Mock(side_effect=[visible, UsageReport(visible.items, True)])
        with self.assertRaisesRegex(ValueError, "更多"):
            disclose_scene(Policies(disclose_usage=wrong), "trace-disclose-hidden")

    def test_group_changes_fields_and_visible_count(self):
        private = UsageReport((ReportItem("held", None, 5),), True)
        shared = UsageReport((ReportItem("final_hold", "gen-7", None),), False)
        share = Mock(side_effect=[private, shared])
        self.assertTrue(disclose_scene(Policies(disclose_usage=share), "trace-disclose-group"))
        self.assertEqual([len(c.args[2]) for c in share.call_args_list], [1, 2])

    def test_sqlite_fixture_has_same_request_under_two_owners(self):
        source = (BalanceIssue("乙", "final_hold", "gen-7", 40),
                  BalanceIssue(OWNER, "held", None, 5),
                  BalanceIssue(OWNER, "final_hold", "gen-7", 10),
                  BalanceIssue(OWNER, "final_hold", "gen-8", 10))

        def audit(db):
            self.assertEqual(db.execute("SELECT held FROM wallets WHERE owner=?", (OWNER,)).fetchone(), (25,))
            self.assertEqual(db.execute("SELECT count(*) FROM stream_usage WHERE final=1").fetchone(), (3,))
            return source

        share = Mock(return_value=UsageReport((ReportItem("final_hold", "gen-7", None),), False))
        lines = disclose_scene(Policies(audit_usage=audit, disclose_usage=share), "trace-disclose-flow")
        self.assertIs(share.call_args.args[1], source)
        self.assertNotIn("gen-8", lines[0])
