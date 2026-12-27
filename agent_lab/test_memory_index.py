from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from .memory_forget import FORGET, OTHER, STYLE
from .memory_index import advance, connect, play, read_heads, seed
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
