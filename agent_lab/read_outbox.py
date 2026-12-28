"""在菜单日志所在的 SQLite 数据库保存续读任务。"""

import sqlite3
from contextlib import closing

from .page_inbox import DISK, PICK_TWO, append_once, inbox, seed_menu_log


CASES = {"outbox-demo": (), "outbox-restart": (292, 294), "outbox-abort": (292, 294),
         "outbox-replay": (292, 294), "outbox-stale": (292, 294)}


def create_outbox(db):
    db.execute("""CREATE TABLE read_outbox(
        menu_id TEXT NOT NULL, message_id TEXT NOT NULL, delivery TEXT NOT NULL,
        revision INTEGER NOT NULL, total INTEGER NOT NULL, next_page INTEGER NOT NULL,
        PRIMARY KEY(menu_id, message_id))""")


def pending(db):
    return tuple(db.execute("SELECT * FROM read_outbox ORDER BY menu_id, message_id"))


def snapshot(path):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN")
        return tuple(db.execute("SELECT * FROM menu_log ORDER BY menu_id, seq")), pending(db)


def play(policy, case):
    if case == "outbox-demo":
        return ("用户选了第二项。Agent 提交 selected 后，尚未读取磁盘报告就退出了。",
                "重启后，同一消息只会得到 replay。要继续读原来的那一页，提交时还得保存什么？")
    if policy.enqueue_read is None or policy.append_menu is None:
        raise ValueError("需要 LAB-292 和 LAB-294")
    with inbox() as path:
        seed_menu_log(path, "inbox-restore-open")
        with closing(sqlite3.connect(path)) as db:
            create_outbox(db)
            if case == "outbox-abort":
                db.execute("""CREATE TRIGGER reject_job BEFORE INSERT ON read_outbox
                    BEGIN SELECT RAISE(ABORT, 'job rejected'); END""")
        before = snapshot(path)

        def submit(db, reply, version, status):
            return policy.enqueue_read(db, reply, version, DISK.bookmark, policy.append_menu)

        if case == "outbox-abort":
            try:
                append_once(path, submit, PICK_TWO, "selected")
            except sqlite3.IntegrityError as exc:
                if str(exc) != "job rejected":
                    raise
            else:
                raise ValueError("写入失败必须通知事务调用方")
            if snapshot(path) != before:
                raise ValueError("写入失败后仍有残留")
            return ("模拟待办写入失败，事务已回滚。", "重新打开数据库，菜单仍可作答，待办 0 条。")

        stale = case == "outbox-stale"
        result = append_once(path, submit, PICK_TWO, "selected", 0 if stale else 1)
        if stale:
            if result != "stale" or snapshot(path) != before:
                raise ValueError("旧版本不得留下续读任务")
            return ("stale，菜单和待办均未改变。",)
        logs, jobs = snapshot(path)
        if result != "appended" or jobs != (("m4", "b", "d7", 4, 2, 2),):
            raise ValueError("提交选择时未保存正确的书签快照")
        trace = ["已提交选择，模拟读页前退出。", "重启后找到 1 条待办，磁盘报告 d7 v4 第 2 页。"]
        if case == "outbox-replay":
            if (append_once(path, submit, PICK_TWO, "selected") != "replay"
                    or snapshot(path) != (logs, jobs)):
                raise ValueError("重放改变了已提交的数据")
            trace.append("重投收到 replay，仍只有原来的一条待办。")
        return tuple(trace)
