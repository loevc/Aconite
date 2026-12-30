"""LAB-446 两个投递者扫到同一张凭证，谁能领取？

调用方已开启 SQLite 写事务。grant 是 LAB-445 扫描得到的 (版本, 副本名)，
扫描之后可能已有人领取或确认。grant_claims 按版本保存当前投递者 owner、
领取代号 generation 和到期时刻 expires，表结构见 grant_store。

只执行一条参数化写语句，同时复核领取条件并返回结果。仅当 grants 仍有
完全匹配的凭证且 grant_acks 中没有同版本同副本的确认时，才允许领取。
首次领取代号为 1。已有租约在 now < expires 时拒绝任何领取，包括同名重试。
到期后允许接管，代号在旧值上加一，即使投递者同名也一样。
成功时保存 owner 和 now + ttl，返回 (新代号, 到期时刻)。
任何条件不满足都返回 None，不改变任何行。now 非负，ttl 为正，输入可信。

只能改 grant_claims，不得管理事务、关闭连接或投递消息。数据库异常原样抛出。
提示　类比 Go 的 QueryRow。考虑 SQLite 的 INSERT ... SELECT、带条件的
ON CONFLICT 和 RETURNING。先查后写会把旧扫描结果误当作当前授权。
复盘　领取后投递者暂停，等到同名实例接管才返回，怎样拒绝迟到的确认？
"""

import sqlite3

from .context_checkpoint import grant_store

HOOK = "claim_pending_grant"


def solve(db: sqlite3.Connection, grant: tuple[int, str], owner: str,
          now: int, ttl: int) -> tuple[int, int] | None:
    raise NotImplementedError("TODO LAB-446")


def check():
    with grant_store() as (db, reader):
        grant = (8, "O'Brien")
        with db:
            db.executemany("INSERT INTO grants VALUES (?, ?)", (grant, (9, "C")))
            db.executemany("INSERT INTO grant_acks VALUES (?, ?)", ((8, "C"), (9, "C")))
        db.execute("BEGIN IMMEDIATE")
        assert solve(db, (7, "B"), "x", 0, 5) is None
        assert solve(db, (8, "B"), "x", 0, 5) is None
        assert solve(db, (9, "C"), "x", 0, 5) is None
        assert db.execute("SELECT * FROM grant_claims").fetchall() == []
        statements = []
        db.set_trace_callback(statements.append)
        try:
            assert solve(db, grant, "d'1", 10, 5) == (1, 15)
        finally:
            db.set_trace_callback(None)
        assert len(statements) == 1 and db.in_transaction
        assert reader.execute("SELECT * FROM grant_claims").fetchall() == []
        db.commit()
        db.execute("BEGIN IMMEDIATE")
        assert solve(db, grant, "d'1", 14, 20) is None
        assert solve(db, grant, "other", 14, 1) is None
        assert solve(db, grant, "d'1", 15, 2) == (2, 17)
        assert solve(db, grant, "other", 20, 4) == (3, 24)
        db.execute("INSERT INTO grant_acks VALUES (?, ?)", grant)
        assert solve(db, grant, "late", 24, 5) is None
        assert db.execute("SELECT * FROM grant_claims").fetchall() == [(8, "other", 3, 24)]
        db.rollback()
        assert reader.execute("SELECT * FROM grant_claims").fetchall() == [(8, "d'1", 1, 15)]
