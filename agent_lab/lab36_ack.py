"""LAB-36 · 防止迟到的确认覆盖新租约。

ack 表示调用方已经收到接收端的成功回执。只有工单和版本匹配、未标记 sent、
当前 owner 与 generation 同时匹配且 now 严格小于 expires 时，才将 sent 置 1，
清空 owner 为 NULL、expires 置 0、保留 generation，并返回 True。
其他情况返回 False，不能改变任何记录。用一条参数化 UPDATE，事务由调用方管理。
提示　想象同一服务名的进程重启，旧进程的响应晚到。哪些字段能区分它们？
复盘　即使数据库拒绝了旧确认，为什么消费者仍需 LAB-20 的幂等判断？
"""

import sqlite3

from .outbox import store

HOOK = "ack"


def solve(db: sqlite3.Connection, ticket: str, version: int, owner: str,
          generation: int, now: int) -> bool:
    raise NotImplementedError("TODO LAB-36")


def check():
    with store() as db:
        db.executescript("""
            INSERT INTO reports VALUES ('A',1,'x','[]'), ('A',2,'x','[]'), ('B',1,'x','[]');
            INSERT INTO outbox VALUES ('A',1,'w',20,2,0), ('A',2,'w',20,2,0), ('B',1,'w',20,2,0);
        """)
        db.execute("BEGIN IMMEDIATE")
        before = db.total_changes
        for args in (("w", 1, 16), ("v", 2, 16), ("w", 2, 20), ("w", 2, 22), ("w", 3, 16)):
            assert solve(db, "A", 1, *args) is False, args
        assert solve(db, "A", 3, "w", 2, 16) is False, "不存在的版本"
        assert db.total_changes == before, "拒绝时不能改动"
        assert solve(db, "A", 1, "w", 2, 19) is True, "有效回执"
        assert solve(db, "A", 1, "w", 2, 19) is False, "重复确认"
        assert db.total_changes == before + 1, "只能更新一次"
        rows = db.execute("SELECT * FROM outbox ORDER BY ticket,version").fetchall()
        assert rows == [("A", 1, None, 0, 2, 1), ("A", 2, "w", 20, 2, 0),
                        ("B", 1, "w", 20, 2, 0)], "释放租约并保留代次"
        assert db.in_transaction, "不能提前提交"
