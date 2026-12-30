"""LAB-447 同名投递者接管后，旧实例的确认还能生效吗？

调用方已开启 SQLite 写事务。grant 是 (版本, 副本名)，owner 和 generation
标识领取者及领取代号，receipt 是消费者返回的非空回执编号。now 为当前时刻。
表结构见 grant_store。grant_acks 供 LAB-445 扫描，grant_proofs 按版本
保存确认来源。历史确认可能缺少来源，不能替它补造证据。

按顺序判断并返回字符串。
1. grants 没有完全匹配的凭证，返回 missing。
2. 已有同版本同副本的确认时，缺少来源返回 unknown。来源的投递者、
   代号和回执编号全部相同返回 duplicate，否则返回 conflict。
   这是核对已发生的交付，即使当前租约已过期也适用。
3. 尚未确认时，若已有孤立来源记录，返回 conflict。否则只有领取者与
   代号均匹配且 now < expires 才能首次确认。未领取或不满足返回 fenced。
4. 首次确认同时追加 grant_acks 与 grant_proofs，返回 accepted。
   其他结果不得写入。保留领取记录，错配副本的确认不能遮住真实凭证。

用保存点保证两次插入一起成功。数据库异常时撤销本次写入并原样抛出，
不得结束调用方事务或关闭连接。提示　类比 JDBC Savepoint。旧实例误写
确认后，下一轮扫描就会漏掉新实例仍需处理的凭证。
复盘　如果历史确认缺少来源，清理凭证之前应当保留哪些证据？
"""

import sqlite3

from .context_checkpoint import grant_store

HOOK = "acknowledge_grant"


def solve(db: sqlite3.Connection, grant: tuple[int, str], owner: str,
          generation: int, receipt: str, now: int) -> str:
    raise NotImplementedError("TODO LAB-447")


def check():
    with grant_store() as (db, reader):
        grant = (8, "B")
        owner = "O'Brien"
        with db:
            db.executemany("INSERT INTO grants VALUES (?, ?)", (grant, (9, "A"), (10, "C"), (11, "D")))
            db.executemany("INSERT INTO grant_acks VALUES (?, ?)", ((8, "X"), (9, "A")))
            db.execute("INSERT INTO grant_claims VALUES (8, ?, 2, 20)", (owner,))
            db.execute("INSERT INTO grant_proofs VALUES (10, 'x', 1, 'old')")
        db.execute("BEGIN IMMEDIATE")
        changes = db.total_changes
        assert solve(db, (8, "X"), owner, 2, "r", 16) == "missing"
        assert solve(db, (9, "A"), owner, 2, "r", 16) == "unknown"
        assert solve(db, (10, "C"), "x", 1, "old", 16) == "conflict"
        assert solve(db, (11, "D"), owner, 2, "r", 16) == "fenced"
        assert solve(db, grant, owner, 1, "r", 16) == "fenced"
        assert solve(db, grant, "x", 2, "r", 16) == "fenced"
        assert solve(db, grant, owner, 2, "r", 20) == "fenced"
        assert db.total_changes == changes
        assert solve(db, grant, owner, 2, "r", 19) == "accepted"
        assert db.in_transaction and reader.execute("SELECT count(*) FROM grant_acks").fetchone() == (2,)
        db.commit()
        assert reader.execute("SELECT * FROM grant_proofs WHERE revision=8").fetchone() == (8, owner, 2, "r")
        assert reader.execute("SELECT * FROM grant_acks WHERE revision=8 ORDER BY replica").fetchall() == [grant, (8, "X")]
        db.execute("BEGIN IMMEDIATE")
        changes = db.total_changes
        assert solve(db, grant, owner, 2, "r", 25) == "duplicate"
        for who, gen, code in ((owner, 1, "r"), ("x", 2, "r"), (owner, 2, "s")):
            assert solve(db, grant, who, gen, code, 25) == "conflict"
        assert db.total_changes == changes
        db.rollback()
    for table in ("grant_acks", "grant_proofs"):
        with grant_store() as (db, _):
            db.execute(f"CREATE TRIGGER fail BEFORE INSERT ON {table} BEGIN SELECT RAISE(ABORT, 'fault'); END")
            db.execute("BEGIN IMMEDIATE")
            db.execute("INSERT INTO grants VALUES (8, 'B')")
            db.execute("INSERT INTO grant_claims VALUES (8, 'x', 1, 20)")
            try:
                solve(db, grant, "x", 1, "r", 16)
            except sqlite3.IntegrityError as error:
                assert str(error) == "fault" and db.in_transaction
                assert db.execute("SELECT * FROM grant_claims").fetchall() == [(8, "x", 1, 20)]
                assert not db.execute("SELECT * FROM grant_acks").fetchall()
                assert not db.execute("SELECT * FROM grant_proofs").fetchall()
            else:
                raise AssertionError("写入失败必须抛出原异常")
