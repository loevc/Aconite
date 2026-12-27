"""LAB-226 两个执行器都读到了同一版进度。

参见 scan_store.SCHEMA。expected 是已验证的旧快照，cursor 是同计划合法的累积进度。
仅当数据库中 tenant、task、plan、revision、position 均匹配，且新 offset 严格前进时，
将 position 和 evidence 一起更新，revision 加一并返回 True。证据用紧凑 JSON 数组
（无空格）。未命中或原地保存返回 False，不插入记录。每次至多一条参数化 UPDATE，
禁止先查后改。连接自动提交，保持打开，不留下未提交事务，数据库错误向上抛出。

提示：类比 Java 乐观锁，关注本次更新的受影响行数。
复盘：如果较晚提交的一方搜索得更远，为什么不能直接覆盖赢家？
"""

from dataclasses import replace
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from .plan_scan import Cursor
from .scan_store import BASE, LONG, SHORT, Row, connect, read, seed

HOOK = "save_scan"


def solve(db: sqlite3.Connection, expected: Row, cursor: Cursor) -> bool:
    raise NotImplementedError("TODO LAB-226")


def check():
    with TemporaryDirectory() as folder:
        path = Path(folder) / "scan.db"
        old = replace(BASE, task="lin's task")
        key = old.tenant, old.task
        neighbor = replace(old, tenant="other")
        seed(path, old, neighbor, BASE)
        with connect(path) as db, connect(path) as peer:
            for field, bad in (("plan", "changed"), ("revision", 9), ("position", 1), ("task", "missing")):
                assert solve(db, replace(old, **{field: bad}), SHORT) is False, field
            assert solve(db, old, Cursor(2, ((0, 0),))) is False
            assert solve(db, old, Cursor()) is False
            statements = []
            db.set_trace_callback(statements.append)
            assert solve(db, old, SHORT) is True
            db.set_trace_callback(None)
            assert len(statements) == 1 and statements[0].strip().upper().startswith("UPDATE")
            assert not db.in_transaction
            assert solve(peer, old, LONG) is False
            current = replace(old, revision=2, position=3, evidence="[[0,0],[2,2]]")
            assert read(peer, key) == current
            assert solve(peer, current, LONG) is True
            assert read(db, key) == replace(old, revision=3, position=5, evidence="[[0,0],[1,4],[2,2]]")
            assert read(db) == BASE and read(db, ("other", old.task)) == neighbor
            assert db.execute("SELECT count(*) FROM scans").fetchone() == (3,)
