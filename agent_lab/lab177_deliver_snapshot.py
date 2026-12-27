"""LAB-177 原子投递工具读数到本地模型收件箱。

见 snapshot_gate.SCHEMA。旧读事务已结束，连接为自动提交模式。
只用一条参数化 INSERT 语句，基于当前启用且代次匹配的工单授权，原样写入 inbox。
仅本次新增一行时返回 True。授权不符、工单缺失、同工单同轮已存在都返回 False。
禁止覆盖旧行。其他数据库异常原样上抛。不要自行开启事务。

提示：想想 JDBC executeUpdate 的返回值。SQLite 可以把查询结果直接用作插入来源。
复盘：授权检查若在旧快照里完成，为什么不能直接沿用其结论？
"""

import sqlite3

from .snapshot_gate import store, toggle

HOOK = "deliver_snapshot"


def solve(db: sqlite3.Connection, ticket: str, generation: int, turn: str, payload: str) -> bool:
    raise NotImplementedError("TODO LAB-177")


def check():
    with store() as (db, admin):
        toggle(admin, 0)
        assert solve(db, "DB-7", 4, "a", "denied") is False
        toggle(admin, 1)
        assert solve(db, "DB-7", 3, "a", "stale") is False
        assert solve(db, "unknown", 5, "a", "missing") is False
        assert admin.execute("SELECT * FROM inbox").fetchall() == []
        sql = []
        db.set_trace_callback(sql.append)
        assert solve(db, "DB-7", 5, "a", "it's full") is True
        assert len(sql) == 1 and not db.in_transaction
        assert solve(db, "DB-7", 5, "a", "edited") is False
        assert solve(db, "DB-8", 3, "a", "healthy") is True
        assert solve(db, "DB-7", 5, "b", "") is True
        assert admin.execute("SELECT * FROM inbox ORDER BY ticket,turn").fetchall() == [
            ("DB-7", "a", 5, "it's full"), ("DB-7", "b", 5, ""), ("DB-8", "a", 3, "healthy")]
        assert db.total_changes == 3
