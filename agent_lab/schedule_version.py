"""两个调度器先读取同一版本，再按固定顺序尝试发布。"""

import sqlite3
from contextlib import closing

from .notice_effects import KEY
from .notice_schedule import NoticeSlot, NoticeTick, checkpoint_fixture, schedule_rows
from .page_inbox import inbox


def version_fixture(path):
    checkpoint_fixture(path)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("""CREATE TABLE schedule_version(
            id INTEGER PRIMARY KEY CHECK(id=1), revision INTEGER NOT NULL)""")
        db.execute("INSERT INTO schedule_version VALUES (1,7)")
        db.execute("UPDATE notices SET done=1 WHERE token IN ('F','A','G','H')")


def revision(db):
    return db.execute("SELECT revision FROM schedule_version WHERE id=1").fetchone()[0]


def attempt(db, publish, expected, save):
    with db:
        db.execute("BEGIN IMMEDIATE")
        result = publish(db, expected, save)
        if not db.in_transaction or type(result) is not bool:
            raise ValueError("返回布尔值，调用方负责事务边界")
        return result


def cas_scene(policy, case):
    if case == "trace-cas-demo":
        return ("甲、乙都基于第 7 版计算。甲先提交第 8 版，将 E 隔离。",
                "乙随后拿到写锁，仍想把 E 放回待查队列。写锁能识别这份旧计划吗？")
    if policy.publish_schedule is None:
        raise ValueError("需要 LAB-349")
    flow = case == "trace-cas-flow"
    if flow and policy.save_notices is None:
        raise ValueError("需要 LAB-348")
    b, c, e = ((KEY[0], token) for token in "BCE")
    calls = []
    with inbox() as path, closing(sqlite3.connect(path)) as left, closing(sqlite3.connect(path)) as right:
        version_fixture(path)
        before = schedule_rows(path)
        first, second = revision(left), revision(right)

        def winner(db):
            calls.append("甲")
            if db is not left or revision(db) != 8:
                raise ValueError("必须先在原事务内推进版本，再调用保存函数")
            if case == "trace-cas-rollback":
                db.execute("DELETE FROM schedule")
                raise sqlite3.IntegrityError("模拟写入中断")
            if flow:
                policy.save_notices(db, (c,), NoticeTick((NoticeSlot(b, 20, 2),), (e,)))
            else:
                db.execute("UPDATE schedule SET due=NULL, failures=4 WHERE token='E'")

        def obsolete(db):
            calls.append("乙")
            raise ValueError("旧版本不能进入保存回调")

        if case == "trace-cas-rollback":
            try:
                attempt(left, policy.publish_schedule, first, winner)
            except sqlite3.IntegrityError as exc:
                if str(exc) != "模拟写入中断" or calls != ["甲"]:
                    raise
                if revision(right) != 7 or schedule_rows(path) != before:
                    raise ValueError("版本与内容必须同时回滚")
                return ("写入中断，乙仍读到第 7 版及完整旧名单。",)
            raise ValueError("不能吞掉保存异常")
        if not attempt(left, policy.publish_schedule, first, winner):
            raise ValueError("首次发布应成功")
        committed = schedule_rows(path)
        expected = [(1, *b, 20, 2), (2, *c, None, 4), (3, *e, None, 4)] if flow else [
            (4, *e, None, 4) if row[2] == "E" else row for row in before]
        if committed != expected or revision(right) != 8:
            raise ValueError("甲的版本与隔离记录必须一起提交")
        if attempt(right, policy.publish_schedule, second, obsolete) or right.total_changes:
            raise ValueError("乙应报告冲突且不写入")
        if calls != ["甲"] or schedule_rows(path) != committed or revision(left) != 8:
            raise ValueError("旧计划覆盖了新进度")
        return ("甲提交第 8 版。乙的第 7 版计划被拒绝，E 仍在隔离名单中。",)
