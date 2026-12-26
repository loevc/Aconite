"""LAB-34 · 把报告和投递意图放进同一个事务。

调用方已开启写事务。用参数化 SQL 先写 reports，再写 outbox，表结构见 outbox.py。
报告来自 LAB-20 的 Delivery，refs 用 json.dumps 默认参数编码，attempt 不入库。
新任务使用 outbox 的默认状态。不要自行提交、回滚或关闭连接。业务键重复时，
保留原报告并让 sqlite3.IntegrityError 原样传给调用方，不做覆盖或静默忽略。
提示　类比 Spring 服务内的两次 DAO 写入。哪一个动作必须等到事务提交以后？
复盘　如果改成先发消息再保存报告，数据库回滚时消费者可能看到什么？
"""

import json
import sqlite3

from .outbox import store
from .team import Delivery

HOOK = "enqueue"


def solve(db: sqlite3.Connection, item: Delivery) -> None:
    raise NotImplementedError("TODO LAB-34")


def check():
    item = Delivery("T'1", 3, "日志 can't write", (3, 1), 7)
    with store() as db:
        db.execute("BEGIN IMMEDIATE")
        solve(db, item)
        assert db.in_transaction, "事务由调用方控制"
        expected = (item.ticket, item.version, item.body, json.dumps(item.refs))
        assert db.execute("SELECT * FROM reports").fetchall() == [expected], "原文和引用"
        assert db.execute("SELECT * FROM outbox").fetchall() == [(item.ticket, 3, None, 0, 0, 0)], "初始状态"
        solve(db, Delivery(item.ticket, 4, "新版", (2,), 1))
        assert db.execute("SELECT count(*) FROM outbox").fetchone() == (2,), "不同版本独立"
        try:
            solve(db, Delivery(item.ticket, 3, "改写", (), 1))
        except sqlite3.IntegrityError:
            assert db.execute("SELECT * FROM reports WHERE version=3").fetchone() == expected, "不可覆盖"
        else:
            raise AssertionError("重复版本应报告冲突")
        db.rollback()
        for table in ("reports", "outbox"):
            assert not db.execute(f"SELECT * FROM {table}").fetchall(), "回滚不得留孤立数据"
