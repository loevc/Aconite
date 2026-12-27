from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from .runtime import Policies
from .plan_scan import Cursor
from .scan_store import BASE, KEY, LONG, MIXED, PLAN, SHORT, START, connect, identity, play, read, seed


class ScanStoreTests(unittest.TestCase):
    def test_reopen_and_scope(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "scan.db"
            seed(path, BASE, replace(BASE, tenant="lab", position=5))
            with connect(path) as db:
                self.assertEqual(read(db), BASE)
                self.assertIsNone(read(db, ("ops", "other")))
                self.assertEqual(read(db, ("lab", KEY[1])).position, 5)

    def test_plan_tracks_order_and_quota(self):
        self.assertNotEqual(identity(MIXED[::-1]), PLAN)
        self.assertNotEqual(identity(start=replace(START, quota=3)), PLAN)
        self.assertEqual(play(Policies(), "scan-store-demo"), ("revision=1 next=2 evidence=[[0,0]]",))

    def test_expected_plan_comes_from_runtime(self):
        hook = Mock(return_value=None)
        self.assertEqual(play(Policies(restore_scan=hook), "cursor-drift"), ("rejected",))
        row, key, plan, total, volumes = hook.call_args.args
        self.assertNotEqual(row.plan, plan)
        self.assertEqual((key, plan, total, volumes), (KEY, PLAN, 6, 4))

    def test_workers_read_before_either_writes(self):
        for case, order in (("save-race", [SHORT, LONG]), ("save-reverse", [LONG, SHORT])):
            hook = Mock(return_value=False)
            lines = play(Policies(save_scan=hook), case)
            first, second = hook.call_args_list
            self.assertIsNot(first.args[0], second.args[0])
            self.assertEqual([call.args[1:] for call in hook.call_args_list], [(BASE, c) for c in order])
            self.assertEqual(lines[-1], "revision=1 next=2 evidence=[[0,0]]")

    def test_new_interpreter_reads_committed_state(self):
        self.assertEqual(play(Policies(), "restart-scan-demo"), ("fresh process: revision=1 next=2",))

    def test_recovery_uses_disk_even_if_ack_missing(self):
        def fixture(db, row, cursor):
            self.assertEqual(cursor, LONG)
            db.execute("UPDATE scans SET revision=2, position=5, evidence='[[0,0],[1,4],[2,2]]'")
            return None

        policy = Policies(save_scan=fixture, restore_scan=Mock(return_value=LONG),
                          reconcile_scan=Mock(return_value="covered"))
        lines = play(policy, "restart-further")
        self.assertEqual(lines, ("wanted=3 stored=5 revision=2", "covered"))
        self.assertEqual(policy.restore_scan.call_args.args[0].position, 5)
        policy.reconcile_scan.assert_called_once_with(1, SHORT, 2, LONG)

    def test_interruption_before_save(self):
        old = Cursor(2, ((0, 0),))
        policy = Policies(save_scan=Mock(), restore_scan=Mock(return_value=old),
                          reconcile_scan=Mock(return_value="resume"))
        self.assertEqual(play(policy, "restart-before")[-1], "resume")
        policy.save_scan.assert_not_called()
        policy.reconcile_scan.assert_called_once_with(1, SHORT, 1, old)
