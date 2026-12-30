"""LAB-463 一次修订改了多张凭证，按行分页会漏掉谁？

给 LAB-462 实现只读 SQLite 回调。表结构见 revision_store。history_meta
只有一行，floor 表示已清理到的修订号。history_changes 每行记录一次
变更，seq 是唯一写入序号，revision 是修订号，version 是凭证版本。
物理清理可能延迟，旧行仍在。调用方已经开启事务，本页共享同一快照。

返回 (floor, end, rows)。只看 max(cursor, floor) < revision <= head，
按 revision 升序取最早的 limit 个不同修订，包含每个修订的全部行。
rows 是 (revision, version) 的元组，按 revision、seq 升序，保留重复。
若范围内还有未读修订，end 为本页最后的修订号，否则为 head，
包括刚好满页、空页和 floor >= head。始终返回原始 floor。

0 <= cursor <= head，limit 为 1 到 100。使用参数化只读查询，
最多读回本页明细、一个 floor 和 limit + 1 个修订号，不能把整段日志
搬进 Python。不得管理事务或关闭连接。无需完成 LAB-462。

提示　类比 Java 批量查询订单和明细。考虑先在哪个粒度判断还有下一页，
再用什么范围查明细。复盘　单个修订特别大时，限制修订数能限制内存吗？
"""

import sqlite3
from contextlib import closing

from .context_checkpoint import revision_store

HOOK = "read_revision_page"


def solve(db: sqlite3.Connection, cursor: int, head: int,
          limit: int) -> tuple[int, int, tuple[tuple[int, int], ...]]:
    raise NotImplementedError("TODO LAB-463")


def check():
    n = 10**15
    with closing(revision_store(3, ((9, 8), (3, 2), (5, 7), (5, 1),
                                    (9, 8), (5, 6), (n, 4)))) as db:
        db.execute("PRAGMA query_only = ON")
        db.execute("BEGIN")
        before = db.total_changes
        first = ((5, 7), (5, 1), (5, 6))
        second = ((9, 8), (9, 8))
        assert solve(db, 0, 10, 1) == (3, 5, first)
        assert solve(db, 5, 10, 1) == (3, 10, second)
        assert solve(db, 3, 10, 2) == (3, 10, first + second)
        assert solve(db, 3, n, 2) == (3, 9, first + second)
        assert solve(db, 9, n, 1) == (3, n, ((n, 4),))
        assert solve(db, 5, 8, 1) == (3, 8, ())
        assert solve(db, 0, 2, 1) == (3, 2, ())
        assert solve(db, 5, 5, 1) == (3, 5, ())
        assert db.in_transaction and db.total_changes == before
    with closing(revision_store(0, ())) as db:
        db.execute("BEGIN")
        assert solve(db, 0, n, 100) == (0, n, ())
