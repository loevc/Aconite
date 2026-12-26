"""LAB-35 · 领取指定版本的待发送报告。

调用方已开启 BEGIN IMMEDIATE。用参数化 SQL 操作 outbox。仅当业务键存在、
sent 为 0 且 expires <= now 时，才能把 owner 改为 worker、expires 改为 now + ttl，
同时将 generation 加一并返回新的整数代次。否则返回 None，不能修改任何行。
同一 worker 在有效期内也不能再次领取。now 非负，ttl 为正，调用方管理事务。
提示　与 LAB-30 对照。若使用 UPDATE RETURNING，记得读取返回行。
复盘　为什么同一个 worker 名称在重启后仍需要新代次？
"""

import sqlite3

from .outbox import store

HOOK = "claim"


def solve(db: sqlite3.Connection, ticket: str, version: int, worker: str,
          now: int, ttl: int) -> int | None:
    raise NotImplementedError("TODO LAB-35")


def check():
    with store() as db:
        db.executescript("""
            INSERT INTO reports VALUES ('A',1,'x','[]'), ('A',2,'x','[]'), ('B',1,'x','[]');
            INSERT INTO outbox(ticket,version,sent) VALUES ('A',1,0), ('A',2,1), ('B',1,0);
        """)
        db.execute("BEGIN IMMEDIATE")
        first = solve(db, "A", 1, "w'1", 0, 5)
        assert type(first) is int and first == 1, "首次领取"
        before = db.total_changes
        for ticket, version, worker in (("A", 1, "w'1"), ("A", 1, "b"), ("A", 2, "b"), ("X", 1, "b")):
            assert solve(db, ticket, version, worker, 4, 5) is None, "未到期、已发送或不存在"
        assert db.total_changes == before, "失败不改动"
        assert solve(db, "A", 1, "b", 5, 3) == 2, "到期瞬间允许接管"
        assert solve(db, "A", 1, "b", 12, 2) == 3, "同名重新领取也需换代"
        rows = db.execute("SELECT * FROM outbox ORDER BY ticket,version").fetchall()
        assert rows == [("A", 1, "b", 14, 3, 0), ("A", 2, None, 0, 0, 1),
                        ("B", 1, None, 0, 0, 0)], "租约范围或到期时间错误"
        assert db.in_transaction, "不要提前提交"
