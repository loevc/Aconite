from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from .runtime import Policies
from .scan_budget import BASE, initialize, play, resume
from .plan_scan import Cursor
from .scan_store import SHORT


class ScanBudgetTests(unittest.TestCase):
    def test_spending_survives_without_position_change(self):
        self.assertEqual(play(Policies(), "debit-demo"), ("next=2 charged=(('a', 2),)",))

    def test_duplicate_attempt_reopens_database(self):
        hook = Mock(return_value=False)
        lines = play(Policies(debit_scan=hook), "debit-repeat")
        self.assertEqual(len(lines), 3)
        self.assertEqual([call.args[1:] for call in hook.call_args_list], [(BASE, t, 2) for t in "aab"])
        self.assertEqual(len({id(call.args[0]) for call in hook.call_args_list}), 3)

    def test_cannot_probe_before_charge(self):
        policy = Policies(restore_scan=Mock(return_value=Cursor(2)),
                          scan_attempt=lambda offset, total, charge, probe, persist: probe())
        with self.assertRaisesRegex(ValueError, "未获授权"):
            play(policy, "attempt-ok")

    @patch("agent_lab.scan_budget.batch", return_value=SHORT)
    def test_interrupt_boundaries(self, batch):
        def record(db, row, token, limit):
            db.execute("INSERT INTO attempts VALUES ('ops','ticket-7','a',2)")
            return True

        def write(db, row, candidate):
            db.execute("UPDATE scans SET position=3, revision=2, evidence='[[0,0],[2,2]]'")
            return True

        def script(offset, total, charge, probe, persist):
            charge()
            persist(probe())
            self.fail("应已中断")

        policy = Policies(restore_scan=Mock(return_value=Cursor(2)), scan_attempt=script,
                          debit_scan=record, save_scan=write)
        for fault, position in (("debit", 2), ("probe", 2), ("save", 3)):
            self.assertEqual(play(policy, f"attempt-{fault}"),
                             (f"interrupted-{fault} next={position} spent=1",))
        self.assertEqual(batch.call_count, 2)

    def test_standalone_audit_does_not_need_sql_hooks(self):
        hook = Mock(return_value="conflict")
        self.assertEqual(play(Policies(audit_attempts=hook), "ledger-jump"), ("conflict",))
        hook.assert_called_once_with(2, 5, 6, (("a", 2), ("b", 4)), 4)

    @patch("agent_lab.scan_budget.batch", return_value=SHORT)
    def test_retry_after_probe_interruption_reads_real_ledger(self, batch):
        def record(db, row, token, limit):
            db.execute("INSERT INTO attempts VALUES ('ops','ticket-7',?,2)", (token,))
            return True

        def script(offset, total, charge, probe, persist):
            charge()
            return persist(probe())

        def write(db, row, candidate):
            db.execute("UPDATE scans SET position=3, revision=2, evidence='[[0,0],[2,2]]'")
            return True

        hook = Mock(side_effect=["retry", "retry", "pause"])
        policy = Policies(restore_scan=lambda row, *args: Cursor(row.position), audit_attempts=hook,
                          debit_scan=record, scan_attempt=script, save_scan=write)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "scan.db"
            initialize(path)
            lines = resume(policy, path, 2, ("probe", "save"))
        self.assertEqual(lines, ("interrupted-probe next=2 spent=1/2", "interrupted-save next=3 spent=2/2",
                                 "pause next=3 spent=2/2"))
        hook.assert_called_with(2, 3, 6, (("try-0", 2), ("try-1", 2)), 2)
        self.assertEqual(batch.call_count, 2)
