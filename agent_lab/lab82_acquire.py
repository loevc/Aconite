"""LAB-82 · 两个执行器读到同一请求，只有新获得调用权的一方可以执行。

参见 reservation.SCHEMA。运行时已登记允许调用的工具，owner 为 NULL 表示未占位。
仅在 (task, request) 存在、tool 匹配且尚未占位时写入非空 worker 并返回 True。
其他情况返回 False，不插入、不修改。即使原 owner 同名也不能再次获得调用权。
连接处于自动提交模式。只用一条参数化写语句完成判断和占位，不先查再写。
不得关闭连接或留下未完成的事务。输入均为非空字符串。
提示　类比 JDBC 的 executeUpdate，区分本次实际修改了行与最后查到自己的名字。
复盘　获胜者提交后、发出请求前进程崩溃，为什么不能据此断言工具已经执行？
"""

from contextlib import closing
import sqlite3

from .reservation import SCHEMA

HOOK = "acquire"


def solve(db: sqlite3.Connection, task: str, request: str, tool: str, worker: str) -> bool:
    raise NotImplementedError("TODO LAB-82")


def check():
    with closing(sqlite3.connect(":memory:", isolation_level=None)) as db:
        db.execute(SCHEMA)
        rows = [("a", "r", "logs", None), ("a", "s", "logs", None), ("b", "r", "logs", None)]
        db.executemany("INSERT INTO dispatch VALUES (?, ?, ?, ?)", rows)
        assert solve(db, "a", "r", "disk", "A") is False, "动作不符"
        assert solve(db, "a", "other", "logs", "A") is False, "不能新增请求"
        statements = []
        db.set_trace_callback(statements.append)
        assert solve(db, "a", "r", "logs", "O'Neil") is True
        db.set_trace_callback(None)
        assert len(statements) == 1, "判断和写入须在同一条语句内"
        assert solve(db, "a", "r", "logs", "O'Neil") is False, "同名重启"
        assert solve(db, "a", "r", "logs", "B") is False, "不能抢占"
        assert not db.in_transaction
        rows[0] = ("a", "r", "logs", "O'Neil")
        assert db.execute("SELECT * FROM dispatch ORDER BY task, request").fetchall() == rows
