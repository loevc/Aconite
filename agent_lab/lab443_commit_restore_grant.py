"""LAB-443 两名调度器拿到同一份试算结果，谁能发放额度？

db 是无活动事务的 SQLite 连接，超时为零。表结构见 grant_store。
bucket 只有 id=1 一行，revision 是整份调度状态的版本。每次队列或桶
变化都推进版本。expected 是试算依据的版本。chosen 是已选中的副本名，
payload 是 LAB-442 成功试算后的完整状态，由调用方编码，不需要解析。

尝试一次 BEGIN IMMEDIATE。仅当取得写锁时遇到 SQLITE_BUSY 才返回 busy，
由调用方稍后重试。取得锁后，按 expected 条件更新桶，版本加一并保存
payload。未命中返回 stale，要求重新试算。命中后向 grants 插入
(新版本, chosen)，两项写入一起提交后返回 granted。禁止覆盖已有凭证。
其余数据库异常原样抛出。任何失败都不能留下部分写入或活动事务。
不要关闭连接、调整超时、循环重试或启动实际补取。

提示　类比 JDBC 的条件更新行数。检查 sqlite_errorcode，表不存在也可能
抛出 OperationalError。复盘　提交时读者仍持有锁，和开始时拿不到写锁
有什么不同？如果提交成功后进程退出，谁负责交付已经生成的凭证？
"""

import sqlite3

from .context_checkpoint import grant_store, grant_snapshot

HOOK = "commit_restore_grant"


def solve(db: sqlite3.Connection, expected: int, chosen: str, payload: str) -> str:
    raise NotImplementedError("TODO LAB-443")


def check():
    with grant_store() as (first, second):
        before = grant_snapshot(first)
        first.execute("BEGIN IMMEDIATE")
        try:
            assert solve(second, 7, "B", "next") == "busy"
            assert not second.in_transaction
        finally:
            first.rollback()
        assert grant_snapshot(first) == before
        assert solve(first, 7, "B", "next") == "granted"
        assert not first.in_transaction
        saved = ((8, "next"), ((8, "B"),))
        assert grant_snapshot(second) == saved
        assert solve(second, 7, "C", "lost") == "stale"
        assert not second.in_transaction and grant_snapshot(first) == saved
        assert solve(second, 8, "O'Brien", "x'y") == "granted"
        assert grant_snapshot(first) == ((9, "x'y"), ((8, "B"), (9, "O'Brien")))
    with grant_store() as (db, reader):
        db.execute("INSERT INTO grants VALUES (8, 'existing')")
        db.commit()
        before = grant_snapshot(reader)
        try:
            solve(db, 7, "B", "next")
        except sqlite3.IntegrityError:
            assert not db.in_transaction and grant_snapshot(reader) == before
        else:
            raise AssertionError("凭证冲突必须回滚并抛出原异常")
        db.execute("DROP TABLE grants")
        db.commit()
        try:
            solve(db, 7, "B", "next")
        except sqlite3.OperationalError as error:
            assert error.sqlite_errorcode == sqlite3.SQLITE_ERROR
            assert not db.in_transaction
            assert reader.execute("SELECT revision, payload FROM bucket").fetchone() == before[0]
        else:
            raise AssertionError("缺表不能当作锁竞争")
