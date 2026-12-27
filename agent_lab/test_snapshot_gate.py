import unittest
from unittest.mock import Mock

from .runtime import Policies
from .snapshot_gate import play, store


class GateTests(unittest.TestCase):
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
