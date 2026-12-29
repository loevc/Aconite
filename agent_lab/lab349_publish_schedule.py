"""LAB-349 多个调度器先后获得写锁，怎样防止旧计划覆盖新快照？

每个调度器计算计划前已在同一读快照取得调度表和 expected 版本号。
现在调用方已在 db 开启 BEGIN IMMEDIATE。schedule_version 表中仅有 id=1
这一行，表结构见 schedule_version.version_fixture。版本号只保护调度表。

expected 必须是 0 到 2**63-2 的整数，排除 bool。非法时不执行 SQL，
抛 ValueError。用一条参数化条件 UPDATE 尝试将匹配的版本加一。
未命中时返回 False，不调用 save，不自动更换 expected 或重试。
命中时将原连接传给 save 一次，成功返回 True。save 已绑定 LAB-348 的
待查项和隔离名单。本函数只更新版本，不自行写调度表。

不得提交或回滚，异常原样上抛，由调用方一起回滚版本及快照。
提示：类比 Java 乐观锁，关注更新影响的行数。复盘：冲突后只把 expected
换成最新值再提交旧计划，会破坏哪个保证？已执行的下游调用能被回滚吗？
"""

import sqlite3
from collections.abc import Callable
from contextlib import closing
from unittest.mock import Mock

from .notice_schedule import schedule_rows
from .page_inbox import inbox
from .schedule_version import attempt, revision, version_fixture

HOOK = "publish_schedule"


def solve(db: sqlite3.Connection, expected: int, save: Callable[[sqlite3.Connection], None]) -> bool:
    raise NotImplementedError("TODO LAB-349")


def check():
    with inbox() as path, closing(sqlite3.connect(path)) as db:
        version_fixture(path)
        before = schedule_rows(path)
        db.execute("BEGIN IMMEDIATE")
        save = Mock()
        for bad in (-1, True, 7.0, 2**63 - 1):
            statements = []
            db.set_trace_callback(statements.append)
            try:
                solve(db, bad, save)
            except ValueError:
                assert not statements
            else:
                raise AssertionError("先验证版本号与递增上限")
            finally:
                db.set_trace_callback(None)
        for stale in (6, 8):
            assert solve(db, stale, save) is False
        save.assert_not_called()
        assert db.in_transaction and db.total_changes == 0
        db.rollback()
        failure = RuntimeError("写入失败")

        def broken(conn):
            assert conn is db and conn.in_transaction and revision(conn) == 8
            conn.execute("DELETE FROM schedule")
            raise failure

        try:
            attempt(db, solve, 7, broken)
        except RuntimeError as exc:
            assert exc is failure
        else:
            raise AssertionError("保存失败必须交给调用方")
        assert revision(db) == 7 and schedule_rows(path) == before
        for number in (0, 7, 2**63 - 2):
            with db:
                db.execute("UPDATE schedule_version SET revision=?", (number,))
            db.execute("BEGIN IMMEDIATE")
            statements = []
            db.set_trace_callback(statements.append)
            try:
                assert solve(db, number, save) is True
            finally:
                db.set_trace_callback(None)
            assert len(statements) == 1 and db.in_transaction
            save.assert_called_once_with(db)
            save.reset_mock()
            assert revision(db) == number + 1
            db.rollback()
            assert revision(db) == number
