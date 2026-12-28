import sqlite3
import unittest
from contextlib import closing
from threading import get_ident
from unittest.mock import Mock

from .page_inbox import inbox
from .read_outbox import GRANT
from .read_receiver import SENT, create_receiver, play, receive_once, records, store_grant, target
from .runtime import Policies


class ReceiverTransactionTests(unittest.TestCase):
    def test_quote_demo_exposes_negation_error(self):
        lines = play(Policies(), "receive-quote-demo")
        self.assertIn("未发现磁盘故障", lines[0])
        self.assertIn("True", lines[1])

    def test_quote_flow_reuses_pages_and_renders_original_lines(self):
        from .read_receiver import REPORTS

        def inspect(db, recipient, key, now):
            self.assertEqual((recipient, now), (SENT.recipient, 13))
            db.execute("SELECT 1")
            return REPORTS[key]

        def script(claims, sources, load):
            load(sources["A"])
            load(sources["B"])
            return 2, 2, 4

        reader = Mock(side_effect=inspect)
        lines = play(Policies(verify_lines=script, open_read=reader), "receive-quote-flow")
        self.assertEqual(reader.call_count, 2)
        self.assertEqual(lines, ("[A 第 2 行] 未发现磁盘故障", "[B 第 2 行] 连接超时", "[C 第 4 行] 剩余空间 42%"))

    def test_quote_failures_reveal_no_partial_evidence(self):
        from .read_receiver import REPORTS

        for case, aliases in (("unknown", ""), ("negation", "A"), ("revoke", "AB")):
            def inspect(db, recipient, key, now):
                db.execute("SELECT 1")
                return REPORTS[key] if key == SENT.key else None

            def reject(claims, sources, load):
                for alias in aliases:
                    load(sources[alias])
                return None

            reader = Mock(side_effect=inspect)
            lines = play(Policies(verify_lines=reject, open_read=reader), "receive-quote-" + case)
            self.assertEqual(lines, ("当前证据不足，无法核实这组引用。",))
            self.assertEqual(reader.call_count, len(aliases))

    def test_quote_renderer_rejects_untrusted_indices_and_repeated_reads(self):
        from .read_receiver import DISK_LINE, REPORTS, SOURCES, render_lines

        for result in ((True,), (0,), (-1,), (1,), (5,), [2], (2, 2)):
            def invalid(claims, sources, load):
                load(SENT.key)
                return result

            with self.assertRaises(ValueError):
                render_lines(Policies(verify_lines=invalid), (DISK_LINE,), SOURCES, REPORTS.get)

        def twice(claims, sources, load):
            load(sources["A"])
            load(sources["C"])

        with self.assertRaisesRegex(ValueError, "读取一次"):
            render_lines(Policies(verify_lines=twice), (DISK_LINE,), SOURCES, REPORTS.get)

    def test_open_demo_uses_distinct_snapshots(self):
        lines = play(Policies(), "receive-open-demo")
        self.assertIn("原事务看到 1，新事务看到 0", lines[0])

    def test_open_scenarios_observe_read_only_snapshots(self):
        def seed(db, ticket, body, now):
            db.execute("INSERT INTO received VALUES (?,?,?,?,?,?,?,?)", (*target(ticket), body))
            return "accepted"

        cases = {
            "owner": [(3, 4), (3, 4)],
            "expire": [(3, 4), (3, 4)],
            "retarget": [(3, 4), (3, 5)],
            "snapshot": [(3, 4), (3, 4), None],
            "flow": [(3, 4), None, (4, 4)],
        }
        for name, expected in cases.items():
            with self.subTest(case=name):
                observed = []
                results = iter({"snapshot": ["磁盘结论", "磁盘结论", None],
                                "flow": ["磁盘结论", None, "磁盘结论"]}.get(name, ["磁盘结论", None]))

                def inspect(db, recipient, key, now):
                    self.assertTrue(db.in_transaction)
                    observed.append(db.execute("SELECT epoch, revision FROM grants").fetchone())
                    self.assertEqual(key, SENT.key)
                    if name == "owner" and len(observed) == 2:
                        self.assertNotEqual(recipient, SENT.recipient)
                    if name == "expire" and len(observed) == 2:
                        self.assertEqual(now, SENT.expires)
                    return next(results)

                lines = play(Policies(open_read=inspect, accept_read=seed), "receive-open-" + name)
                self.assertEqual(observed, expected)
                self.assertNotIn("磁盘结论", "".join(lines))

    def test_open_rejects_write_extra_query_and_leaked_body(self):
        def write(db, *args):
            db.execute("DELETE FROM received")

        def twice(db, *args):
            db.execute("SELECT 1")
            db.execute("SELECT 2")

        def leak(db, *args):
            db.execute("SELECT 1")
            return "磁盘结论"

        for hook, error in ((write, sqlite3.OperationalError), (twice, ValueError), (leak, ValueError)):
            with self.assertRaises(error):
                play(Policies(open_read=hook), "receive-open-owner")

    def test_concurrent_connections_see_one_committed_receipt(self):
        workers = set()

        def fixture(db, ticket, body, now):
            self.assertTrue(db.in_transaction)
            workers.add(get_ident())
            if len(workers) == 1:
                db.execute("INSERT INTO received VALUES (?,?,?,?,?,?,?,?)", (*target(SENT), body))
                return "accepted"
            self.assertEqual(records(db, "received"), ((*target(SENT), body),))
            return "duplicate"

        lines = play(Policies(accept_read=fixture), "receive-race")
        self.assertEqual(len(workers), 2)
        self.assertIn("共收录 1 条", lines[0])

    def test_invalid_receipt_rolls_back_and_preserves_grants(self):
        def mutate(db, *args):
            db.execute("DELETE FROM grants")
            return "denied"

        def stray(db, *args):
            db.execute("INSERT INTO received VALUES (?,?,?,?,?,?,?,?)", (*target(SENT), "错误"))
            return "denied"

        with inbox() as path, closing(sqlite3.connect(path)) as admin:
            with admin:
                create_receiver(admin)
                store_grant(admin, SENT)
            for hook in (mutate, stray, Mock(return_value="accepted"), Mock(return_value="ok")):
                with self.assertRaises(ValueError):
                    receive_once(path, hook, SENT, "原文", 12)
                self.assertEqual(records(admin, "received"), ())
                self.assertEqual(len(records(admin, "grants")), 1)

    def test_receiver_observes_committed_regrant_after_send(self):
        def inspect(db, ticket, body, now):
            self.assertEqual((ticket.epoch, now), (3, 13))
            self.assertEqual(records(db, "grants")[0][-2], 4)
            return "denied"

        policy = Policies(guard_read=Mock(side_effect=[GRANT, SENT]), accept_read=inspect)
        self.assertIn("收录 0 条", play(policy, "receive-flow")[-1])

    def test_revoked_repeat_keeps_prior_record(self):
        outcomes = iter(["accepted", "duplicate", "conflict", "denied"])

        def script(db, ticket, body, now):
            outcome = next(outcomes)
            if outcome == "accepted":
                db.execute("INSERT INTO received VALUES (?,?,?,?,?,?,?,?)", (*target(SENT), body))
            if outcome == "denied":
                self.assertEqual(records(db, "grants"), ())
            return outcome

        self.assertIn("已保存 1 条", play(Policies(accept_read=script), "receive-repeat")[-1])
        self.assertIn("已保存 0 条", play(Policies(accept_read=Mock(return_value="denied")), "receive-revoke")[-1])
