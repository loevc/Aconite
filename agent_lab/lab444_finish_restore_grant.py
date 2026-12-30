"""LAB-444 扣费和凭证已写入事务，读锁阻塞提交时该重做哪一步？

db 使用 SQLite 回滚日志，超时为零。调用方已开启写事务并完成所有写入，
把结束事务的责任交给你。本题独立于 LAB-443，上一题的异常处理约定不变。
retries 是非负的额外提交次数。pause 是模拟等待的回调，可能释放读锁，
也可能抛出异常。它接收从 1 开始的重试编号，不操作写连接。

立即尝试提交。成功返回 committed。仅当提交报 SQLITE_BUSY 且事务仍然
有效时允许重试。还有次数时，在下一次提交前调用一次 pause。次数用尽则
回滚并返回 deferred，交给上层重新调度。其他数据库错误或回调异常必须
清理活动事务并原样抛出。不要关闭连接、重放写入、调整超时或实际睡眠。

提示　类比 JDBC 提交阶段的异常处理。留意 db.in_transaction 和异常的
sqlite_errorcode。重复执行扣费会破坏余额，遗留事务又会让其他副本无法写入。
复盘　如果提交成功后进程退出，怎样找到尚未交给消费者的凭证？
"""

import sqlite3
from collections.abc import Callable

from .context_checkpoint import grant_snapshot, grant_store, stage_blocked_grant

HOOK = "finish_restore_grant"


def solve(db: sqlite3.Connection, retries: int, pause: Callable[[int], None]) -> str:
    raise NotImplementedError("TODO LAB-444")


def check():
    with grant_store() as (db, reader):
        before = grant_snapshot(reader)
        stage_blocked_grant(db, reader, 8, "B")
        calls = []
        changes = db.total_changes

        def release(attempt):
            assert db.in_transaction and grant_snapshot(reader) == before
            calls.append(attempt)
            if attempt == 2:
                reader.rollback()

        assert solve(db, 2, release) == "committed"
        assert calls == [1, 2] and not db.in_transaction and db.total_changes == changes
        assert grant_snapshot(reader) == ((8, "state-8"), ((8, "B"),))
        db.execute("BEGIN IMMEDIATE")
        assert solve(db, 0, calls.append) == "committed"
        assert calls == [1, 2] and not db.in_transaction
    for limit in (0, 2):
        with grant_store() as (db, reader):
            before = grant_snapshot(reader)
            stage_blocked_grant(db, reader, 8, "B")
            calls = []
            assert solve(db, limit, calls.append) == "deferred"
            assert not db.in_transaction and calls == list(range(1, limit + 1))
            reader.rollback()
            assert grant_snapshot(reader) == before
    with grant_store() as (db, reader):
        before = grant_snapshot(reader)
        stage_blocked_grant(db, reader, 8, "B")
        cancelled = RuntimeError("停止等待")

        def cancel(attempt):
            raise cancelled

        try:
            solve(db, 1, cancel)
        except RuntimeError as error:
            assert error is cancelled and not db.in_transaction
        else:
            raise AssertionError("不能吞掉回调异常")
        reader.rollback()
        assert grant_snapshot(reader) == before
    with grant_store() as (db, reader):
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("CREATE TABLE delivery(id INTEGER REFERENCES grants(revision) DEFERRABLE INITIALLY DEFERRED)")
        db.execute("BEGIN")
        db.execute("INSERT INTO delivery VALUES (99)")
        calls = []
        try:
            solve(db, 2, calls.append)
        except sqlite3.IntegrityError:
            assert not calls and not db.in_transaction
        else:
            raise AssertionError("延迟外键错误应原样抛出")
