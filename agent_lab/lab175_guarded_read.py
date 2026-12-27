"""LAB-175 把授权判断和工具取值放进同一条参数化 SELECT。

见 snapshot_gate.SCHEMA。工单必须启用且代次与预检时相同，主机由对应授权行决定。
返回该主机指定工具的 value。任何条件不满足或无读数返回 None。空字符串是有效值。
禁止改数据或管理事务。连接可能已处于只读事务内。

提示：回想 Java JDBC 的 PreparedStatement。若先查权限再查值，两条语句之间谁能插进来？
复盘：工单撤权又恢复后，enabled 和预检时相同，为什么旧提案仍然失效？
"""

import sqlite3

from .snapshot_gate import store, toggle

HOOK = "guarded_read"


def solve(db: sqlite3.Connection, ticket: str, generation: int, tool: str) -> str | None:
    raise NotImplementedError("TODO LAB-175")


def check():
    with store() as (db, admin):
        admin.execute("INSERT INTO reading VALUES ('alpha',?,?)", ("it's empty", ""))
        statements = []
        db.set_trace_callback(statements.append)
        assert solve(db, "DB-7", 3, "logs") == "no space"
        assert len(statements) == 1, "只允许一条查询"
        assert solve(db, "DB-8", 3, "logs") == "healthy"
        assert solve(db, "DB-7", 3, "it's empty") == ""
        assert solve(db, "DB-8", 3, "disk") is None
        assert solve(db, "unknown", 3, "logs") is None
        toggle(admin, 0)
        assert solve(db, "DB-7", 4, "logs") is None
        toggle(admin, 1)
        assert solve(db, "DB-7", 3, "logs") is None
        assert solve(db, "DB-7", 5, "logs") == "no space"
        assert db.total_changes == 0 and not db.in_transaction
