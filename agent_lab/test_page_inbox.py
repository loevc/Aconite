import sqlite3
import unittest
from contextlib import closing
from threading import get_ident
from unittest.mock import Mock

from .localized_report import LOST_KEY
from .page_inbox import DISK, NETWORK, Bookmark, Reading, attempt, inbox, play, publish_once, race, rows, visible_pages
from .runtime import Policies


class PageInboxTests(unittest.TestCase):
    def test_retry_reloads_after_competing_commit(self):
        from .page_inbox import MenuState, RETRY_CASES, VAGUE

        reply = RETRY_CASES["inbox-retry-limit"][0]
        counts = []

        def restore(db, menu_id, budget):
            self.assertEqual(db.execute("PRAGMA query_only").fetchone(), (1,))
            counts.append(db.execute("SELECT count(*) FROM menu_log").fetchone()[0])
            return MenuState(2) if len(counts) == 1 else MenuState(1, (VAGUE,))

        def write(db, message, version, status):
            if message == reply and version == 0:
                return "stale"
            db.execute("INSERT INTO menu_log VALUES ('m4', ?, ?, ?, ?)",
                       (version + 1, message.message_id, message.text, status))
            return "appended"

        def script(budget, load, decide, append):
            self.assertEqual(budget, 1)
            self.assertEqual(decide(load())[1], "ask")
            self.assertEqual(append(0, "open"), "stale")
            self.assertEqual(decide(load())[1], "stop")
            self.assertEqual(append(1, "exhausted"), "appended")
            return "stop"

        decisions = [(MenuState(1, (reply,)), "ask"), (MenuState(0, (VAGUE, reply), "exhausted"), "stop")]
        policy = Policies(retry_menu=script, restore_menu=restore, append_menu=write,
                          advance_menu=Mock(side_effect=decisions))
        self.assertEqual(play(policy, "inbox-retry-limit")[-1], "最终动作 stop")
        self.assertEqual(counts, [0, 1])

    def test_retry_never_reads_without_confirmed_selection(self):
        read = Mock()
        policy = Policies(retry_menu=Mock(return_value=2), resolve_menu_pick=Mock(), read_report=read)
        for name in ("cancel", "busy", "replay", "flow"):
            with self.assertRaisesRegex(ValueError, "提交结果"):
                play(policy, "inbox-retry-" + name)
        read.assert_not_called()

    def test_menu_writers_use_distinct_transactions_and_restore_winner(self):
        from .page_inbox import MenuReply, MenuState, VAGUE

        workers = []

        def scripted(db, reply, expected, status):
            self.assertTrue(db.in_transaction)
            workers.append(get_ident())
            if len(workers) == 2:
                self.assertEqual(db.execute("SELECT count(*) FROM menu_log WHERE menu_id='m4'").fetchone(), (2,))
                return "stale"
            db.execute("INSERT INTO menu_log VALUES ('m4', 2, ?, ?, ?)", (reply.message_id, reply.text, status))
            return "appended"

        def restore(db, menu_id, budget):
            mid, text, status = db.execute("SELECT message_id, text, status FROM menu_log WHERE menu_id=? AND seq=2",
                                           (menu_id,)).fetchone()
            return MenuState(0, (VAGUE, MenuReply(menu_id, mid, text)), status)

        lines = play(Policies(append_menu=scripted, restore_menu=restore), "inbox-append-flow")
        self.assertEqual(len(set(workers)), 2)
        self.assertIn("剩余 0 次", lines[1])
        self.assertEqual(lines[-1], "本菜单已提交 2 条")

    def test_menu_append_rejects_unreported_write(self):
        def invalid(db, *args):
            db.execute("UPDATE menu_log SET text='改写'")
            return "stale"

        with self.assertRaisesRegex(ValueError, "日志变更"):
            play(Policies(append_menu=invalid), "inbox-append-stale")

    def test_restore_sees_only_committed_messages(self):
        from .page_inbox import MenuState, PICK_TWO, VAGUE

        def restore(db, menu_id, budget):
            self.assertTrue(db.in_transaction)
            self.assertEqual(db.execute("PRAGMA query_only").fetchone(), (1,))
            ids = db.execute("SELECT message_id FROM menu_log WHERE menu_id=? ORDER BY seq", (menu_id,)).fetchall()
            self.assertEqual(ids, expected)
            return state

        for case in ("open", "rollback", "done"):
            expected = [("a",), ("b",)] if case == "done" else [("a",)]
            state = MenuState(0, (VAGUE, PICK_TWO), "selected") if case == "done" else MenuState(1, (VAGUE,))
            lines = play(Policies(restore_menu=restore), "inbox-restore-" + case)
            self.assertIn(state.status, lines[0])

    def test_restore_flow_parses_only_new_reply(self):
        from .page_inbox import MenuState, PICK_TWO, VAGUE

        restored = MenuState(1, (VAGUE,))

        def advance(menu, state, reply, parse):
            self.assertEqual(state, restored)
            if reply == VAGUE:
                return state, "ignore"
            return MenuState(0, (VAGUE, PICK_TWO), "selected"), parse(reply.text)

        policy = Policies(restore_menu=Mock(return_value=restored), advance_menu=advance,
                          parse_menu_reply=Mock(return_value=2))
        self.assertIn("剩余 0 次", play(policy, "inbox-restore-flow")[-1])
        policy.parse_menu_reply.assert_called_once_with(PICK_TWO.text)

    def test_chat_refuses_second_parse_of_replayed_reply(self):
        from .page_inbox import MenuState

        def script(menu, state, reply, parse):
            parse(reply.text)
            return MenuState(1, (reply,)), "ask"

        policy = Policies(advance_menu=script, parse_menu_reply=Mock(return_value="clarify"))
        with self.assertRaisesRegex(ValueError, "重放"):
            play(policy, "inbox-chat-repeat")
        policy.parse_menu_reply.assert_called_once()

    def test_chat_reads_once_after_clarification(self):
        from .page_inbox import MenuState

        steps = iter(("ask", "ignore", 2, "ignore"))

        def script(menu, state, reply, parse):
            action = next(steps)
            if action == "ignore":
                return state, action
            parse(reply.text)
            return MenuState(state.remaining - 1, state.seen + (reply,), "open" if action == "ask" else "selected"), action

        policy = Policies(advance_menu=script, parse_menu_reply=Mock(side_effect=["clarify", 2]),
                          menu_fields=Mock(return_value=("service",)), resolve_menu_pick=Mock(return_value=DISK.bookmark),
                          read_report=Mock(return_value=Reading(4, 2, "磁盘结论", None)))
        lines = play(policy, "inbox-chat-flow")
        self.assertEqual(lines.count("忽略回复"), 2)
        self.assertEqual(policy.parse_menu_reply.call_count, 2)
        policy.resolve_menu_pick.assert_called_once()
        policy.read_report.assert_called_once()

    def test_text_correction_passes_only_selected_index_to_snapshot(self):
        parse = Mock(return_value=2)
        pick = Mock(return_value=DISK.bookmark)
        read = Mock(return_value=Reading(4, 2, "磁盘结论", None))
        policy = Policies(parse_menu_reply=parse, resolve_menu_pick=pick, read_report=read)
        self.assertIn("磁盘结论", play(policy, "inbox-text-flow")[0])
        parse.assert_called_once_with("选1，改选第２个")
        self.assertEqual(pick.call_args.args[1:3], ("m4", 2))
        read.assert_called_once()

    def test_text_intents_and_invalid_outputs_never_trigger_reading(self):
        policy = Policies(resolve_menu_pick=Mock(), read_report=Mock())
        for intent in ("cancel", "clarify"):
            policy.parse_menu_reply = Mock(return_value=intent)
            play(policy, "inbox-text-flow")
        for invalid in (True, 0, 10, "2", None):
            policy.parse_menu_reply = Mock(return_value=invalid)
            with self.assertRaises(ValueError):
                play(policy, "inbox-text-flow")
        policy.resolve_menu_pick.assert_not_called()
        policy.read_report.assert_not_called()

    def test_valid_syntax_may_exceed_shown_menu(self):
        pick = Mock(return_value="invalid")
        policy = Policies(parse_menu_reply=Mock(return_value=3), resolve_menu_pick=pick, read_report=Mock())
        self.assertIn("重新选择", play(policy, "inbox-text-range")[0])
        self.assertEqual(pick.call_args.args[2], 3)
        policy.read_report.assert_not_called()

    def test_menu_pick_keeps_original_display_order(self):
        pick = Mock(return_value=DISK.bookmark)
        read = Mock(return_value=Reading(4, 2, "磁盘结论", None))
        policy = Policies(menu_fields=Mock(return_value=("service",)), resolve_menu_pick=pick, read_report=read)
        lines = play(policy, "inbox-pick-flow")
        self.assertIn("订单", lines[2])
        self.assertIn("磁盘结论", lines[-1])
        menu, reply_id, index, current = pick.call_args.args
        self.assertEqual(menu.shown, (NETWORK.bookmark, DISK.bookmark))
        self.assertEqual((reply_id, index, current), (menu.menu_id, 2, tuple(reversed(menu.shown))))
        self.assertEqual(read.call_args.args[1:], ("d7", DISK.bookmark))

    def test_menu_pick_rejects_wrong_or_expired_target_before_reading(self):
        policy = Policies(menu_fields=Mock(return_value=("service",)), read_report=Mock())
        for case in ("flow", "revoked", "changed", "stale", "range"):
            policy.resolve_menu_pick = Mock(return_value=NETWORK.bookmark if case == "flow" else DISK.bookmark)
            with self.subTest(case=case), self.assertRaises(ValueError):
                play(policy, "inbox-pick-" + case)
        policy.resolve_menu_pick = Mock(return_value="refresh")
        self.assertIn("刷新", play(policy, "inbox-pick-flow")[-1])
        policy.read_report.assert_not_called()

    def test_report_menu_receives_only_available_metadata(self):
        for case, turn in (("expired", 3), ("finished", 4)):
            fields = Mock(return_value=())
            lines = play(Policies(menu_fields=fields), "inbox-menu-" + case)
            items, = fields.call_args.args
            self.assertEqual([item.turn for item in items], [turn])
            self.assertFalse(hasattr(items[0], "delivery"))
            self.assertEqual(lines[1:], ("1. 连接诊断",))

    def test_report_menu_clarifies_before_reading(self):
        policy = Policies(choose_bookmark=Mock(return_value="ask"), menu_fields=Mock(return_value=("service", "day")),
                          read_report=Mock())
        lines = play(policy, "inbox-menu-flow")
        self.assertEqual(len(lines), 5)
        self.assertIn("库存 · 日期 周二", lines[1])
        self.assertNotIn("阅读轮次", "".join(lines))
        policy.read_report.assert_not_called()
        policy.choose_bookmark.return_value = DISK.bookmark
        with self.assertRaises(ValueError):
            play(policy, "inbox-menu-flow")
        policy.menu_fields.assert_called_once()

    def test_report_menu_rejects_ambiguous_or_private_fields(self):
        for fields in ((), ("day",), ("delivery",), ("service", "service"), ("turn", "day")):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                play(Policies(menu_fields=Mock(return_value=fields)), "inbox-menu-same")

    def test_focus_hands_the_correct_delivery_to_reader(self):
        read = Mock(return_value=Reading(2, 2, "网络结论", None))
        choose = Mock(return_value=NETWORK.bookmark)
        lines = play(Policies(choose_bookmark=choose, read_report=read), "inbox-focus-flow")
        choose.assert_called_once_with(5, None, (NETWORK, DISK))
        self.assertEqual(read.call_args.args[1:], ("d8", NETWORK.bookmark))
        self.assertEqual(lines, ("d8 v2/2 网络结论",))

    def test_focus_does_not_read_when_ambiguous_or_unrelated(self):
        policy = Policies(choose_bookmark=Mock(return_value="ask"), read_report=Mock())
        self.assertIn("请指定", play(policy, "inbox-focus-flow")[0])
        for case, wrong in (("flow", DISK.bookmark), ("named", NETWORK.bookmark),
                            ("unknown", NETWORK.bookmark), ("break", NETWORK.bookmark), ("done", DISK.bookmark)):
            policy.choose_bookmark.return_value = wrong
            with self.subTest(case=case), self.assertRaises(ValueError):
                play(policy, "inbox-focus-" + case)
        policy.read_report.assert_not_called()

    def test_replay_reuses_bookmark_across_read_transactions(self):
        saved = Bookmark("d7", 3, 2, 2)
        first = Reading(3, 1, "旧版观察", saved)
        last = Reading(3, 2, "旧版结论", None)
        read = Mock(side_effect=[first, last, last])
        lines = play(Policies(read_report=read), "inbox-read-replay")
        self.assertEqual(lines, ("v3/1 旧版观察", "v3/2 旧版结论", "v3/2 旧版结论"))
        self.assertEqual([c.args[2] for c in read.call_args_list], [None, saved, saved])
        self.assertEqual(len({c.args[0] for c in read.call_args_list}), 3)

    def test_missing_page_cannot_be_replaced_by_new_version(self):
        first = Reading(3, 1, "旧版观察", Bookmark("d7", 3, 2, 2))
        read = Mock(side_effect=[first, Reading(4, 2, "新版结论", None)])
        with self.assertRaisesRegex(ValueError, "旧页缺失"):
            play(Policies(read_report=read), "inbox-read-expired")
        read = Mock(side_effect=[first, None])
        self.assertIn("失效", play(Policies(read_report=read), "inbox-read-expired")[-1])

    def test_bookmark_survives_publish_between_turns(self):
        def publish(db, *args):
            db.execute("UPDATE published SET revision=4 WHERE delivery='d7'")
            return "published"

        read = Mock(side_effect=[Reading(3, 1, "旧版观察", Bookmark("d7", 3, 2, 2)),
                                 Reading(3, 2, "旧版结论", None)])
        lines = play(Policies(read_report=read, publish_report=publish), "inbox-read-flow")
        self.assertEqual(lines[-1], "v3/2 旧版结论")

    def test_uncommitted_pointer_is_invisible_to_other_connection(self):
        with inbox() as path, closing(sqlite3.connect(path)) as reader:
            with reader:
                reader.execute("INSERT INTO pages VALUES ('d7', 3, 1, '旧版')")
                reader.execute("INSERT INTO published VALUES ('d7', 3, 1)")

            def switch(db, *args):
                db.execute("UPDATE published SET revision=4 WHERE delivery='d7'")
                self.assertEqual(visible_pages(reader, "d7"), ((3, 1, "旧版"),))
                return "published"

            publish_once(path, switch, 4, 1)
            self.assertEqual(visible_pages(reader, "d7")[0][0], 4)

    def test_reader_sees_only_committed_complete_version(self):
        def receive(db, key, body):
            db.execute("INSERT INTO pages VALUES ('d7', 4, 3, ?)", (body,))
            return "accepted"

        def publish(db, delivery, revision, total):
            if len(rows(db)) == 3:
                return "pending"
            db.execute("UPDATE published SET revision=4, total=3 WHERE delivery='d7'")
            return "published"

        lines = play(Policies(receive_page=receive, publish_report=publish), "inbox-publish-flow")
        self.assertIn("v3/1", lines[0])
        self.assertNotIn("v4/", lines[0])
        self.assertEqual(lines[1].count("v4/"), 3)
        self.assertNotIn("v3/", lines[1])

    def test_wrong_page_numbers_rejected_even_with_matching_count(self):
        policy = Policies(publish_report=Mock(return_value="published"))
        with self.assertRaisesRegex(ValueError, "不完整"):
            play(policy, "inbox-publish-hole")

    def test_nonpublication_cannot_change_pointer(self):
        def invalid(db, *args):
            db.execute("INSERT INTO published VALUES ('d7', 4, 1)")
            return "pending"

        with inbox() as path, closing(sqlite3.connect(path)) as reader:
            with self.assertRaisesRegex(ValueError, "指针"):
                publish_once(path, invalid, 4, 2)
            self.assertEqual(visible_pages(reader, "d7"), ())

    def test_two_workers_see_committed_prefix(self):
        workers = []

        def scripted(db, key, body):
            self.assertTrue(db.in_transaction)
            workers.append(get_ident())
            if len(workers) == 1:
                db.execute("INSERT INTO pages VALUES ('d7', 4, 2, ?)", (body,))
                return "accepted"
            self.assertEqual(len(rows(db)), 2)
            return "duplicate"

        lines = play(Policies(receive_page=scripted), "inbox-race")
        self.assertEqual(len(set(workers)), 2)
        self.assertEqual(lines[-1], "已提交页码 1,2")

    def test_conflict_preserves_winner_in_either_order(self):
        def script(db, key, body):
            if len(rows(db)) == 2:
                return "conflict"
            db.execute("INSERT INTO pages VALUES ('d7', 4, 2, ?)", (body,))
            return "accepted"

        with inbox() as path:
            bodies = ("甲", "乙")
            results = race(path, script, bodies)
            self.assertCountEqual(results, ("accepted", "conflict"))
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(rows(db)[-1][-1], bodies[results.index("accepted")])

    def test_inconsistent_write_is_rolled_back(self):
        def invalid(db, key, body):
            db.execute("UPDATE pages SET body='覆盖'")
            return "duplicate"

        with inbox() as path, closing(sqlite3.connect(path)) as db:
            first = rows(db)
            for hook in (invalid, Mock(return_value="accepted")):
                with self.assertRaises(ValueError):
                    attempt(path, hook, LOST_KEY, "乙")
                self.assertEqual(rows(db), first)
