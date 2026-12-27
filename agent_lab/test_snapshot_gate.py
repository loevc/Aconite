import unittest
from unittest.mock import Mock

from .runtime import Policies
from .snapshot_gate import collect, play, store


class GateTests(unittest.TestCase):
    def test_incomplete_pair_never_reaches_inbox(self):
        policy = Policies(guarded_read=Mock(), read_snapshot=Mock(return_value=None),
                          deliver_snapshot=Mock())
        self.assertEqual(play(policy, "inbox-restore"), ("incomplete",))
        policy.deliver_snapshot.assert_not_called()

    def test_no_payload_in_withheld_output(self):
        policy = Policies(guarded_read=Mock(), read_snapshot=Mock(return_value=("x", "y")),
                          deliver_snapshot=Mock(return_value=False))
        self.assertEqual(play(policy, "inbox-revoke"), ("withheld",))
        self.assertEqual(policy.deliver_snapshot.call_args.args[1:],
                         ("DB-7", 3, "turn-1", '{"logs": "x", "disk": "y"}'))

    def test_delivery_must_be_visible_to_second_connection(self):
        policy = Policies(guarded_read=Mock(), read_snapshot=Mock(return_value=("x", "y")),
                          deliver_snapshot=Mock(return_value=True))
        with self.assertRaisesRegex(ValueError, "已提交"):
            play(policy, "inbox-repair")

    def test_inbox_reports_persisted_payload(self):
        def fixture(db, *args):
            db.execute("INSERT INTO inbox(ticket,generation,turn,payload) VALUES (?,?,?,?)", args)
            return True

        policy = Policies(guarded_read=Mock(), read_snapshot=Mock(return_value=("x", "y")),
                          deliver_snapshot=fixture)
        self.assertEqual(play(policy, "inbox-repair"), ('inbox={"logs": "x", "disk": "y"}',))

    def test_writer_advances_while_reader_keeps_old_view(self):
        with store() as (db, admin):
            def probe(conn, tools, read):
                conn.execute("BEGIN")
                try:
                    conn.execute("SELECT * FROM access_rule").fetchall()
                    read("logs")
                    query = "SELECT generation FROM access_rule WHERE ticket='DB-7'"
                    self.assertEqual(conn.execute(query).fetchone(), (3,))
                    self.assertEqual(admin.execute(query).fetchone(), (5,))
                    self.assertEqual(admin.execute(
                        "SELECT value FROM reading WHERE tool='disk'").fetchone(), ("40%",))
                finally:
                    conn.rollback()

            policy = Policies(guarded_read=Mock(return_value="x"), read_snapshot=probe)
            collect(policy, db, admin, (0, 1))

    def test_read_outside_transaction_fails(self):
        policy = Policies(guarded_read=Mock(), read_snapshot=lambda db, tools, read: read("logs"))
        with self.assertRaisesRegex(ValueError, "同一事务"):
            play(policy, "pair-repair")
        policy.guarded_read.assert_not_called()

    def test_partial_buffer_is_hidden(self):
        policy = Policies(guarded_read=Mock(), read_snapshot=Mock(return_value=None))
        self.assertEqual(play(policy, "pair-revoke"), ("incomplete",))

    def test_admin_commits_are_visible(self):
        self.assertEqual(play(Policies(), "gate-demo"), (
            "DB-7 generation=3 enabled=1", "DB-7 generation=4 enabled=0",
            "DB-7 generation=5 enabled=1"))

    def test_proposal_keeps_old_generation(self):
        hook = Mock(return_value=None)
        self.assertEqual(play(Policies(guarded_read=hook), "gate-return"), ("blocked",))
        self.assertEqual(hook.call_args.args[1:], ("DB-7", 3, "logs"))

    def test_empty_reading_is_visible(self):
        self.assertEqual(play(Policies(guarded_read=Mock(return_value="")), "gate-live"), ("logs=",))

    def test_fresh_store_per_replay(self):
        with store() as (_, admin):
            admin.execute("DELETE FROM reading")
        with store() as (db, _):
            self.assertEqual(db.execute("SELECT count(*) FROM reading").fetchone(), (4,))
