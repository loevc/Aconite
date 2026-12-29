import sqlite3
import unittest
from contextlib import closing
from unittest.mock import Mock

from .answer_delivery import initialize, publish, read_view, refresh_scene
from .page_inbox import inbox
from .runtime import Policies


class AnswerDeliveryTests(unittest.TestCase):
    def test_revoke_and_restore_invalidates_even_identical_view(self):
        with inbox() as path:
            initialize(path)
            old = read_view(path)
            with closing(sqlite3.connect(path)) as db, db:
                for allowed in (0, 1):
                    db.execute("UPDATE visibility SET allowed=? WHERE number=42", (allowed,))
            new = read_view(path)
            self.assertEqual(old.slots, new.slots)
            self.assertEqual(new.version, old.version + 2)
            self.assertFalse(publish(path, old.version, ("supported", (42, 71))))
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(list(db.execute("SELECT * FROM answers")), [])

    def test_refresh_rejects_relabelled_old_draft(self):
        def invalid(budget, read, draft, submit):
            old = read()
            verdict = draft(old)
            self.assertFalse(submit(old.version, verdict))
            current = read()
            draft(current)
            submit(current.version, verdict)

        with self.assertRaisesRegex(ValueError, "同一版本"):
            refresh_scene(Policies(refresh_answer=invalid), "trace-refresh-revoke")

    def test_scripted_two_rounds(self):
        for case, expected in (("revoke", "#8"), ("churn", "暂缓展示"), ("flow", "#42、#63")):
            def script(budget, read, draft, submit):
                self.assertEqual(budget, 2)
                old = read()
                self.assertFalse(submit(7, draft(old)))
                current = read()
                self.assertEqual(current.version, 8)
                self.assertNotEqual(old.slots, current.slots)
                self.assertEqual(submit(8, draft(current)), case != "churn")
                return "deferred" if case == "churn" else "published"

            remap = Mock(side_effect=[("supported", (42, 71)), ("conflict", (42, 63))])
            policy = Policies(refresh_answer=script, remap_verdict=remap, weigh_reports=Mock())
            lines = refresh_scene(policy, "trace-refresh-" + case)
            self.assertIn(expected, lines[-1])
            if case == "flow":
                before, after = [entry.args[1] for entry in remap.call_args_list]
                self.assertEqual(before[:3], after[:3])
                self.assertIsNone(before[-1][1])
                self.assertEqual(after[-1][1].kind, "pass")
