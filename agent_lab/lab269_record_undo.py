"""LAB-269 第二行写入冲突，怎样撤回第一行又保留冲突回执？

Runtime 已开启外层事务，可能已有其他写入。调用 apply 恰好一次，它不结束事务。
True 表示整批成功，保留修改并追加一条 committed 回执。False 可能留下部分写入，
只撤销本次 apply 的写入，追加一条 stale 回执。表结构见 receipt_store。
保留之前的回执，同一请求允许多次尝试。正常返回 None，外层负责最终提交。
不得提交、关闭连接或回滚整个事务。写入或回执异常原样传播，由外层回滚全部。

提示：类比 JDBC 的 Savepoint，查清 SQLite 的 ROLLBACK TO 与 RELEASE 各负责什么。
复盘：为什么不能把会自行提交的 LAB-267 solve 直接作为这里的 apply？
"""

import sqlite3
from collections.abc import Callable
from contextlib import closing

from .preferences import UndoReceipt, read_receipts, receipt_store, stored

HOOK = "record_undo"


def solve(db: sqlite3.Connection, request: str, plan: str, apply: Callable[[], bool]) -> None:
    raise NotImplementedError("TODO LAB-269")


def check():
    for success in (False, True):
        with closing(receipt_store()) as db:
            initial = stored(db)
            db.execute("INSERT INTO receipt VALUES ('r', 'p', 'stale')")
            db.execute("UPDATE preference SET version=5 WHERE slot='style'")
            before = stored(db)
            calls = []

            def apply():
                db.execute("UPDATE preference SET version=6 WHERE slot='language'")
                calls.append(stored(db))
                return success

            assert solve(db, "r", "p", apply) is None
            assert len(calls) == 1 and db.in_transaction
            assert stored(db) == (calls[0] if success else before)
            assert read_receipts(db) == (UndoReceipt("r", "p", "stale"),
                                         UndoReceipt("r", "p", "committed" if success else "stale"))
            db.rollback()
            assert stored(db) == initial and not read_receipts(db)
    with closing(receipt_store()) as db:
        db.execute("""CREATE TRIGGER fault BEFORE INSERT ON receipt
                      BEGIN SELECT RAISE(ABORT, '回执失败'); END""")

        def update():
            db.execute("UPDATE preference SET version=9")
            return True

        try:
            with db:
                db.execute("BEGIN")
                solve(db, "x", "y", update)
        except sqlite3.IntegrityError as error:
            assert str(error) == "回执失败"
        else:
            raise AssertionError("回执错误必须交给外层事务")
        assert stored(db) == initial and not read_receipts(db)
    with closing(receipt_store()) as db:
        failure = RuntimeError("写入中断")

        def interrupted():
            db.execute("UPDATE preference SET version=7")
            raise failure

        try:
            with db:
                db.execute("BEGIN")
                solve(db, "x", "y", interrupted)
        except RuntimeError as error:
            assert error is failure
        else:
            raise AssertionError("写入异常不可转换为版本冲突")
        assert stored(db) == initial and not read_receipts(db)
