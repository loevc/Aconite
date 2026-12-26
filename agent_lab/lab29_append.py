"""LAB-29 · 在调用方事务里幂等追加一条 Agent 观察。

先看 journal.py 的 SCHEMA。输入 Entry 的 task 非空、seq 为正整数。
使用参数化 SQL 写入 journal。主键不存在时插入并返回 inserted。
同一主键、工具名与值均相同则返回 duplicate。主键相同但任一字段不同返回 conflict。
后两种情况不得改动记录。调用方已开启写事务，不得提交、回滚或关闭连接。
提示　类似 JDBC 中复用上层传入的 Connection。注意 SQLite 的 REPLACE 会改变旧行。
复盘　为什么不能仅靠观察正文判断是否是重复请求？
"""

import sqlite3

from .journal import Entry, connect, read
from .runtime import Event

HOOK = "append"


def solve(db: sqlite3.Connection, entry: Entry) -> str:
    raise NotImplementedError("TODO LAB-29")


def check():
    first = Entry("A'1", 1, Event("logs", "can't write 中文"))
    other = Entry("B", 1, first.event)
    later = Entry(first.task, 2, first.event)
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")
        for entry in (first, other, later):
            assert solve(db, entry) == "inserted", entry
        before = db.total_changes
        assert solve(db, first) == "duplicate", "重复提交"
        for event in (Event("logs", "different"), Event("status", first.event.value)):
            assert solve(db, Entry(first.task, 1, event)) == "conflict", event
        assert db.total_changes == before, "重复或冲突不能改写"
        assert read(db, first.task) == (first, later), "原文、顺序或隔离错误"
        assert read(db, "B") == (other,), "另一个工单"
        assert db.in_transaction, "保留上层事务"
        db.rollback()
        assert read(db, first.task) == (), "撤销后不留记录"
