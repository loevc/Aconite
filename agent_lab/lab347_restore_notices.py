"""LAB-347 重启时，怎样合并旧调度记录和最新收件箱？

db 是调用方开启的只读事务。先校验 now 为非负整数，排除 bool，非法时
不查询并抛 ValueError。用一条查询读取 notices 与 schedule，保持原事务。
表结构见 notice_inbox.prepare 和 notice_schedule.checkpoint_fixture。
时间均为同一时间轴上的绝对秒。返回 NoticeTick，此处 parked 是全部隔离键。

只考虑 notices 中 done=0 的通知，按 (batch_id, token) 匹配旧调度记录。
已完成或已删除通知的旧记录无需校验。有效通知按以下规则恢复：
1. 没有旧记录时视为新增，due=now，failures=0。
2. 已有记录的 due 为非负整数，failures 为整数 0 到 3 时，原值照用。
3. 已有记录的 due 为 NULL 且 failures 为整数 4 时，继续隔离。
4. 其他组合均抛 ValueError，不能返回部分结果。position 为可信顺序号。

pending 按 due 升序，同一时刻已有项先按 position 升序，再放新增项，
新增项按 (batch_id, token) 字典序。parked 按 position 升序。不得调用下游。
提示：类比 Java JDBC 读取可空列，注意区分关联不到记录和记录本身含 NULL。
复盘：恢复后若只保存 LAB-346 返回的新增隔离键，旧隔离任务下次会怎样？
"""

import sqlite3
from contextlib import closing

from .notice_effects import KEY
from .notice_inbox import ROW
from .notice_schedule import NoticeSlot, NoticeTick, checkpoint_fixture, read_checkpoint
from .page_inbox import inbox

HOOK = "restore_notices"


def solve(db: sqlite3.Connection, now: int) -> NoticeTick:
    raise NotImplementedError("TODO LAB-347")


def check():
    with inbox() as path:
        checkpoint_fixture(path)
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("BEGIN")
            for invalid in (-1, True, 1.5):
                statements = []
                db.set_trace_callback(statements.append)
                try:
                    solve(db, invalid)
                except ValueError:
                    assert not statements and db.in_transaction
                else:
                    raise AssertionError("先校验当前时间")
                finally:
                    db.set_trace_callback(None)
            db.execute("UPDATE schedule SET failures=-1 WHERE token IN ('gone','D')")
            db.execute("INSERT INTO notices VALUES (?,?,?,?,?,?,?,?,?,?)", ("new", *ROW[1:]))
            db.execute("INSERT INTO schedule VALUES (8,?,?,NULL,4)", (KEY[0], "G"))
        a, b, c, e, f, g, h = ((KEY[0], token) for token in "ABCEFGH")
        expected = (NoticeSlot(f, 10, 1), NoticeSlot(e, 12, 3), NoticeSlot(a, 12, 1),
                    NoticeSlot(("new", "A"), 12), NoticeSlot(h, 12), NoticeSlot(b, 20, 2))
        assert read_checkpoint(path, solve, 12) == NoticeTick(expected, (c, g))
        for due, failures in ((None, 0), (0, 4), (-1, 2), (2.5, 1), (0, 1.5), (5, -1), (None, 5)):
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("UPDATE schedule SET due=?,failures=? WHERE token='B'", (due, failures))
            try:
                read_checkpoint(path, solve, 12)
            except ValueError:
                pass
            else:
                raise AssertionError("拒绝损坏的旧记录")
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("UPDATE notices SET done=1")
        assert read_checkpoint(path, solve, 0) == NoticeTick((), ())
