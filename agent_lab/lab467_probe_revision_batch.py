"""LAB-467 批量追加失败，怎样找出第一条错误记录又不留下试写结果？

调用方已开启 SQLite 事务，保留着更早的写入。批次有 size 行，编号从 0
开始。write(k) 在同一连接上按原顺序试写前 k 行，1 <= k <= size。
它可能先写入若干行，随后抛出 sqlite3.IntegrityError。约束立即生效，
同一起点的结果稳定，失败的前缀再追加行仍会失败。没有事务外副作用，
回调不会结束外层事务。禁止直接查询业务表猜测错误位置。

返回首个失败行的零基下标，全部合法或空批次返回 None。最多调用
size.bit_length() 次 write，空批次不调用。每次试写前数据库都须与
进入 solve 时一致。无论成功或失败，撤销本次试写并释放自己的保存点。
其他异常清理后原样抛出。不提交、不回滚外层事务，不关闭连接。

提示　类比 Java 批处理故障排查。将“全部成功”也算作一种可能，
画出前缀长度与首错下标之间的关系。SQLite 的 ROLLBACK TO 会保留
保存点，注意它和 RELEASE 的职责。无需完成 LAB-466。
复盘　试写次数少是否意味着写入的总行数也少？如果回调会发消息，
数据库回滚还能保证探测无副作用吗？
"""

import sqlite3
from collections.abc import Callable
from contextlib import closing

from .context_checkpoint import revision_sink

HOOK = "probe_revision_batch"


def solve(db: sqlite3.Connection, size: int, write: Callable[[int], None]) -> int | None:
    raise NotImplementedError("TODO LAB-467")


def check():
    with closing(revision_sink()) as db:
        db.execute("BEGIN")
        db.execute("INSERT INTO applied_rows VALUES (6,0,9)")

        def unchanged():
            assert db.in_transaction
            assert db.execute("SELECT * FROM applied_rows").fetchall() == [(6, 0, 9)]

        for size in (0, 1, 2, 7, 16, 31):
            for bad in range(size + 1):
                calls = []

                def write(k):
                    unchanged()
                    calls.append(k)
                    assert 1 <= k <= size and len(calls) <= size.bit_length()
                    db.executemany("INSERT INTO applied_rows VALUES (6,?,9)",
                                   ((0 if i == bad else i + 1,) for i in range(k)))

                result = solve(db, size, write)
                unchanged()
                if bad == size:
                    assert result is None
                else:
                    assert type(result) is int and result == bad

        failure = sqlite3.OperationalError("试写中断")

        def interrupt(k):
            db.execute("INSERT INTO applied_rows VALUES (6,1,8)")
            raise failure

        try:
            solve(db, 4, interrupt)
        except sqlite3.OperationalError as exc:
            assert exc is failure
        else:
            raise AssertionError("运行故障不能当作约束冲突")
        unchanged()
        db.rollback()
        assert not db.execute("SELECT * FROM applied_rows").fetchall()
