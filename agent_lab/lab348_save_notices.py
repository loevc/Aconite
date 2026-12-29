"""LAB-348 调度结果如何一次保存，避免重启后丢失旧隔离名单？

本题假定只有一个调度器。调用方在 db 开启 BEGIN IMMEDIATE，负责提交或
回滚。parked 是 LAB-347 恢复出的全部旧隔离键，tick 是 LAB-346 本次结果，
其 parked 只含新增隔离键。输入的 (batch_id, token) 均为可信字符串对。

写入前验证三个序列内和序列之间的键均不重复。pending 必须按 due 非降序，
due 为非负 SQLite 有符号 64 位整数，failures 为 0 到 3 的整数，排除 bool。
非法时抛 ValueError，不能产生任何写入。

用参数化 SQL 清空并重建 schedule，结构见 notice_schedule.checkpoint_fixture。
按 tick.pending、parked、tick.parked 的顺序从 1 连续编号，各段内保持原序。
待查项保留 due 和 failures，隔离项使用 NULL 和 4。空快照也要清空旧记录。
只写 schedule，不改 notices。按编号逐行插入，可用 executemany。返回 None，
不结束事务，数据库异常原样上抛。调用方会在第三行注入一次写入失败。

提示：类比 Java Spring 事务边界。想想在函数内吞掉异常，外层事务会看到什么。
复盘：两个调度器先后拿到写锁时，较晚拿锁的一方一定持有较新的快照吗？
"""

import sqlite3
from contextlib import closing

from .notice_inbox import rows
from .notice_schedule import (NoticeSlot, NoticeTick, checkpoint_fixture, schedule_rows,
                              write_checkpoint)
from .page_inbox import inbox

HOOK = "save_notices"
Key = tuple[str, str]


def solve(db: sqlite3.Connection, parked: tuple[Key, ...], tick: NoticeTick) -> None:
    raise NotImplementedError("TODO LAB-348")


def check():
    a, b, c, d = (("r'1", "A"), ("r2", "A"), ("r2", "C"), ("r2", "D"))
    first = NoticeSlot(b, 0, 3)
    second = NoticeSlot(a, 0)
    tick = NoticeTick((first, second), (d,))
    with inbox() as path:
        checkpoint_fixture(path)
        original = rows(path)
        before = schedule_rows(path)
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("BEGIN IMMEDIATE")

            def invalid(old, pending, new):
                try:
                    solve(db, old, NoticeTick(pending, new))
                except ValueError:
                    assert db.total_changes == 0 and db.in_transaction
                else:
                    raise AssertionError("必须在写入前完成校验")

            invalid((c, c), (), ())
            invalid((), (), (d, d))
            invalid((c,), (), (d, c))
            invalid((b,), (first,), ())
            invalid((), (first,), (b,))
            invalid((), (first, first), ())
            invalid((), (NoticeSlot(a, 1), first), ())
            for value in (-1, True, 1.0, 2**63):
                invalid((), (first, NoticeSlot(a, value)), ())
            for value in (-1, True, 1.0, 4):
                invalid((), (first, NoticeSlot(a, 1, value)), ())
        try:
            write_checkpoint(path, solve, (c,), tick, interrupt=True)
        except sqlite3.IntegrityError as exc:
            assert str(exc) == "checkpoint interrupted" and schedule_rows(path) == before
        else:
            raise AssertionError("第三行写入失败时必须上抛")
        write_checkpoint(path, solve, (c,), tick)
        assert schedule_rows(path) == [(1, *b, 0, 3), (2, *a, 0, 0), (3, *c, None, 4), (4, *d, None, 4)]
        write_checkpoint(path, solve, (), NoticeTick((), ()))
        assert schedule_rows(path) == [] and rows(path) == original
