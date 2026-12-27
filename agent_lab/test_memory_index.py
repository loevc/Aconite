from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from .memory_forget import FORGET, OTHER, STYLE
from .memory_index import advance, connect, documents, play, read_heads, seed
from .runtime import Policies


class IndexTests(unittest.TestCase):
    def test_database_reopens_by_tenant(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "test.db"
            seed(path)
            with connect(path) as db:
                self.assertEqual(read_heads(db, OTHER.owner), (("style", 9, "outside"),))
                self.assertEqual(read_heads(db), (("language", 1, "m2"), ("style", 1, "m1")))

    def test_replay_preserves_delivery_order(self):
        policy = Policies(advance_index=Mock(side_effect=["applied", "stale"]))
        play(policy, "index-lag")
        self.assertEqual([c.args[1] for c in policy.advance_index.call_args_list], [FORGET, STYLE])

    def test_transaction_rolls_back_on_error(self):
        def broken(db, change):
            self.assertTrue(db.in_transaction)
            db.execute("UPDATE heads SET source=NULL")
            raise ValueError("fault")

        with TemporaryDirectory() as folder:
            path = Path(folder) / "test.db"
            seed(path)
            with connect(path) as db:
                before = read_heads(db)
                with self.assertRaisesRegex(ValueError, "fault"):
                    advance(Policies(advance_index=broken), db, FORGET)
                self.assertFalse(db.in_transaction)
                self.assertEqual(read_heads(db), before)

    def test_cleanup_failure_rolls_back_both_changes(self):
        def write(db, change):
            db.execute("UPDATE heads SET version=2, source=NULL WHERE tenant='ops' AND slot='style'")
            return "applied"

        def cleanup(db, owner):
            self.assertIsNone(read_heads(db)[1][2])
            db.execute("DELETE FROM docs WHERE tenant='ops' AND doc='summary-v1'")
            self.assertEqual(db.execute("SELECT count(*) FROM refs WHERE doc='summary-v1'").fetchone(), (0,))
            raise ValueError("cleanup failed")

        with TemporaryDirectory() as folder:
            path = Path(folder) / "test.db"
            seed(path)
            policy = Policies(advance_index=write, prune_memory=cleanup)
            with connect(path) as db:
                with self.assertRaisesRegex(ValueError, "cleanup failed"):
                    advance(policy, db, FORGET, prune=True)
            with connect(path) as db:
                self.assertEqual(read_heads(db)[1], ("style", 1, "m1"))
                self.assertIn("summary-v1", documents(db))
                self.assertEqual(db.execute("SELECT count(*) FROM refs WHERE doc='summary-v1'").fetchone(), (2,))

    def test_cleanup_runs_even_on_replayed_event(self):
        policy = Policies(advance_index=Mock(return_value="duplicate"), prune_memory=Mock(return_value=0))
        play(policy, "prune-idempotent")
        self.assertEqual(policy.prune_memory.call_count, 2)
