"""LAB-345 下游已完成唤醒，本地确认前进程退出，重试怎么做？

db 是自动提交的 SQLite 连接，表见 notice_inbox.prepare。key 为可信的
(batch_id, token)。用参数化 SQL 精确定位。不存在返回 "missing"，done=1
返回 "done"，两种情况都不得写入或调用下游。本题记录不会被删除或换内容。

待处理时，在无事务且读游标已释放的情况下调用一次 wake(key, status)。
下游按原键持久化去重，首次和重复成功均返回 True。False 或 TimeoutError
表示本次无法确认，返回 "retry"，不写库。其他异常原样传播。不要循环重试。

确认成功后，仅当该键仍待处理时才把 done 改为 1。由本次完成更新返回
"applied"，若另一个执行者抢先确认则不写入并返回 "done"。不手动开启事务。
不要向下游发送正文、用户身份或数据库连接。下游只登记内部唤醒信号。

提示：类比 Go database/sql 的 RowsAffected。先画两个 worker 的时序图，
标出读取与更新之间可能发生的状态变化。复盘：若下游不支持持久化去重，
本地的条件更新能否阻止两次外部操作？
"""

import sqlite3
from collections.abc import Callable
from contextlib import closing
from unittest.mock import Mock

from .notice_effects import KEY, seed
from .notice_inbox import ROW, prepare, rows
from .page_inbox import inbox

HOOK = "execute_notice"
Key = tuple[str, str]


def solve(db: sqlite3.Connection, key: Key, wake: Callable[[Key, str], bool]) -> str:
    raise NotImplementedError("TODO LAB-345")


def check():
    with inbox() as path:
        prepare(path)
        seed(path)
        other = ("batch'2", KEY[1])
        extra = (*other, *ROW[2:8], "reset", 0)
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("INSERT INTO notices VALUES (?,?,?,?,?,?,?,?,?,?)", extra)
        with closing(sqlite3.connect(path, isolation_level=None)) as db:
            wake = Mock()
            assert solve(db, (KEY[0], "B"), wake) == "missing"
            wake.assert_not_called()
            for response in (False, TimeoutError()):
                wake = Mock(side_effect=[response])
                assert solve(db, KEY, wake) == "retry"
                wake.assert_called_once_with(KEY, "changed")
            failure = RuntimeError("服务配置错误")
            try:
                solve(db, KEY, Mock(side_effect=failure))
            except RuntimeError as exc:
                assert exc is failure
            else:
                raise AssertionError("只处理下游超时")
            assert not db.in_transaction and db.total_changes == 0
            wake = Mock(return_value=True)
            assert solve(db, other, wake) == "applied"
            assert solve(db, other, wake) == "done"
            wake.assert_called_once_with(other, "reset")
            assert db.total_changes == 1 and not db.in_transaction
            assert rows(path) == [extra[:-1] + (1,), ROW]

            def competing(key, status):
                assert not db.in_transaction and rows(path)[1] == ROW
                with closing(sqlite3.connect(path, timeout=0)) as rival, rival:
                    rival.execute("UPDATE notices SET done=1 WHERE batch_id=?", (KEY[0],))
                return True

            assert solve(db, KEY, competing) == "done"
            assert db.total_changes == 1 and not db.in_transaction
            assert rows(path)[1] == ROW[:-1] + (1,)
