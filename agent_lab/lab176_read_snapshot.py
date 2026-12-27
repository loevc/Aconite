"""LAB-176 让多次工具读取共享同一个 SQLite 快照。

连接空闲，isolation_level=None。非空 tools 需要显式开启一个延迟事务。
依次调用 read(tool)，保留重复项，全部成功后提交，返回按输入排列的值元组。
遇到 None 立即回滚并返回 None。回调抛异常要回滚并原样抛出。空输入直接返回 ()。
所有出口都要归还空闲连接。仅通过回调读数据，禁止占用写锁。

提示：类比 Go 的 sql.Tx。SQLite WAL 模式下快照在首次读取时建立。
复盘：管理端已提交撤权，为什么第二次读取仍能返回值？缓存结果何时才可以交给模型？
"""

from collections.abc import Callable
import sqlite3
from unittest.mock import Mock, call

from .snapshot_gate import store, toggle

HOOK = "read_snapshot"


def solve(db: sqlite3.Connection, tools: tuple[str, ...],
          read: Callable[[str], str | None]) -> tuple[str, ...] | None:
    raise NotImplementedError("TODO LAB-176")


def check():
    with store() as (db, admin):
        sql = []
        db.set_trace_callback(sql.append)
        assert solve(db, (), Mock(side_effect=AssertionError)) == () and not sql

        def version(tool):
            assert db.in_transaction
            row = db.execute("SELECT generation FROM access_rule WHERE ticket='DB-7'").fetchone()
            toggle(admin, 0)
            return str(row[0])

        assert solve(db, ("logs", "logs"), version) == ("3", "3")
        assert not db.in_transaction and sql[-1].strip().upper().startswith("COMMIT")
        read = Mock(side_effect=["", None, "unexpected"])
        assert solve(db, ("a", "b", "c"), read) is None
        assert read.call_args_list == [call("a"), call("b")]
        assert not db.in_transaction and sql[-1].strip().upper().startswith("ROLLBACK")
        error = RuntimeError("断开")
        try:
            solve(db, ("logs",), Mock(side_effect=error))
        except RuntimeError as exc:
            assert exc is error
        else:
            raise AssertionError("异常被吞掉")
        assert not db.in_transaction and sql[-1].strip().upper().startswith("ROLLBACK")
