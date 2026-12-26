"""LAB-30 · 用一条条件 UPDATE 推进工单版本。

调用方已打开写事务。仅当 heads 表存在指定 task 且当前 version 与 expected 相等，
将版本增加一并返回 True，否则不修改且返回 False。expected 为非负整数。
只发一条参数化 UPDATE，不能先查询、补建工单或自行结束事务。
提示　对照 MyBatis 乐观锁插件。看看 sqlite3.Cursor.rowcount 能告诉你什么。
复盘　如果先查版本再无条件写入，两个消费者持有相同旧版本时会发生什么？
"""

import sqlite3

from .journal import connect, version

HOOK = "advance"


def solve(db: sqlite3.Connection, task: str, expected: int) -> bool:
    raise NotImplementedError("TODO LAB-30")


def check():
    with connect() as db:
        db.executemany("INSERT INTO heads VALUES (?, ?)", [("A'1", 3), ("B", 3)])
        db.execute("BEGIN IMMEDIATE")
        for task, old, succeeds in [("A'1", 3, True), ("A'1", 3, False), ("A'1", 5, False),
                                    ("missing", 0, False), ("A'1", 4, True)]:
            statements = []
            db.set_trace_callback(statements.append)
            try:
                result = solve(db, task, old)
            finally:
                db.set_trace_callback(None)
            assert result is succeeds, (task, old)
            assert len(statements) == 1 and statements[0].lstrip().upper().startswith("UPDATE"), "单条 UPDATE"
        assert version(db, "A'1") == 5 and version(db, "B") == 3, "只更新目标工单"
        assert version(db, "missing") is None, "不自动创建"
        assert db.in_transaction, "事务由上层管理"
        db.rollback()
        assert version(db, "A'1") == 3, "允许上层回滚"
