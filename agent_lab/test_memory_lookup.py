import unittest
from unittest.mock import Mock

from .memory_forget import FOREIGN, LANGUAGE, LIN
from .memory_lookup import PAGES, play
from .runtime import Policies


class LookupTests(unittest.TestCase):
    def test_demo_exposes_distinct_orders(self):
        ranked, stored = play(Policies(), "lookup-demo")
        self.assertTrue(ranked.startswith("ranked=('summary-v1'"))
        self.assertTrue(stored.startswith("stored=('lang'"))

    def test_only_metadata_passes_to_query(self):
        def script(db, owner, keys):
            self.assertEqual(db.execute("PRAGMA query_only").fetchone(), (1,))
            self.assertEqual((owner, keys), (LIN, PAGES["lookup-missing"]))
            return (LANGUAGE,)

        self.assertEqual(play(Policies(load_hits=script), "lookup-missing"), ("lang language@1",))

    def test_wrong_owner_is_blocked(self):
        with self.assertRaisesRegex(ValueError, "越界"):
            play(Policies(load_hits=Mock(return_value=(FOREIGN,))), "lookup-order")
