"""LAB-228 为一次物理探测预扣预算。

对照 scan_store.SCHEMA 和 scan_budget.LEDGER。row 是旧快照，token 是非空尝试编号，
limit 为该租户该任务本轮固定的非负总上限。只在以下条件全部满足时插入一条尝试：
当前 scans 行的租户、任务、计划、版本、位置仍匹配，任务累计次数小于 limit，
且 token 未在该任务使用。记录 row.position。仅本次成功插入返回 True，否则 False。
不修改 scans。用单条参数化 INSERT 完成判断与写入。自动提交，不开额外事务，
不关闭连接，不吞掉无关数据库异常。相同位置换新 token 仍要计费。

提示：类比 JDBC 返回的更新行数。想想两个连接同时观察到最后一次余额时会发生什么。
复盘：扣费后进程退出、探测尚未发生，为什么这里仍保留这笔费用？
"""

from dataclasses import replace
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from .scan_budget import BASE, LEDGER, connect, history, seed
from .scan_store import Row, read

HOOK = "debit_scan"


def solve(db: sqlite3.Connection, row: Row, token: str, limit: int) -> bool:
    raise NotImplementedError("TODO LAB-228")


def check():
    with TemporaryDirectory() as folder:
        path = Path(folder) / "budget.db"
        other = replace(BASE, tenant="dev")
        sibling = replace(BASE, task="other")
        empty = replace(BASE, task="empty")
        seed(path, BASE, other, sibling, empty)
        with connect(path) as db, connect(path) as peer:
            db.execute(LEDGER)
            for field, bad in (("task", "missing"), ("plan", "old"), ("revision", 3), ("position", 1)):
                assert solve(db, replace(BASE, **{field: bad}), "stale", 2) is False, field
            assert solve(db, empty, "a'b", 0) is False
            statements = []
            db.set_trace_callback(statements.append)
            assert solve(db, BASE, "a'b", 2) is True
            db.set_trace_callback(None)
            assert len(statements) == 1 and not db.in_transaction
            assert solve(peer, BASE, "a'b", 2) is False
            assert solve(peer, other, "a'b", 1) is True
            assert solve(peer, sibling, "a'b", 1) is True
            assert solve(peer, BASE, "second", 2) is True
            assert solve(db, BASE, "third", 2) is False
            assert history(db) == (("a'b", 2), ("second", 2))
            assert read(db) == BASE and not peer.in_transaction
