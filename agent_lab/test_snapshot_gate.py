import unittest
from unittest.mock import Mock

from .runtime import Policies
from .snapshot_gate import collect, play, store


class GateTests(unittest.TestCase):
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
