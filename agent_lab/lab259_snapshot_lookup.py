"""LAB-259 在回调开始前固定 SQLite 读快照。

db 是开启 WAL 的本地只读查询连接，isolation_level=None。scan() 使用同一连接分页，
它可能在第一次查询之前就让另一连接提交索引淘汰。调用 scan 恰好一次，原样返回结果。
若调用方尚未开启事务，自行开启普通读事务。无论事务归谁，在进入回调前都要对 main
库的 docs 表做实际读取以建立快照（空表也适用）。回调结束时仅结束自己开启的事务，
异常时也要释放自己的快照，原样传播异常。不得提交或回滚外层事务，不得改写数据、
关闭连接、变更连接设置或阻塞写入方。scan 不会自行控制事务。

提示：类比 JDBC 的延迟事务。只执行 BEGIN 或读取常量，是否已经访问了数据库页？
复盘：快照能让两页结果一致，为什么交付前还要做 253 的用户版本检查？
"""

from collections.abc import Callable
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from .memory_index import connect, documents, seed
from .memory_lookup import evict

HOOK = "snapshot_lookup"


def solve(db: sqlite3.Connection, scan: Callable[[], tuple[str, ...]]) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-259")


def check():
    for outer in (False, True):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "lab.db"
            seed(path)
            with connect(path) as db:
                db.execute("PRAGMA journal_mode=WAL")
                db.execute("PRAGMA query_only=ON")
                initial = documents(db)
                if outer:
                    db.execute("BEGIN")
                calls = []

                def scan():
                    calls.append(1)
                    assert db.in_transaction
                    evict(path)
                    return documents(db)

                assert solve(db, scan) == initial and calls == [1]
                assert db.in_transaction == outer
                if outer:
                    assert documents(db) == initial
                error = RuntimeError("read failed")

                def fail():
                    assert db.in_transaction
                    raise error

                try:
                    solve(db, fail)
                except RuntimeError as exc:
                    assert exc is error
                else:
                    raise AssertionError("不得吞掉回调异常")
                assert db.in_transaction == outer
                if outer:
                    assert documents(db) == initial
                    db.rollback()
                assert "lang" not in documents(db)
                assert db.execute("PRAGMA query_only").fetchone() == (1,)
