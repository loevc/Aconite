"""LAB-312 两个后台执行者看到同一条到期任务，谁可以领取？

调用方已开启 BEGIN IMMEDIATE。表结构见 evidence_journal.create_intents、
create_wakeups 和 wake_workers.create_leases。worker 为非空字符串，库内字段合法。
now 为非负整数，ttl 为正整数，两者都排除 bool。无效时间参数先抛 ValueError。

1. 仅考虑 wakeups 中 resume_at <= now 且仍有匹配 intents 的记录。两表及租约均用
   (run_id, token) 对应。跳过 expires > now 的租约，包括同一 worker 的租约。
2. 在可领集合中按 resume_at、run_id 升序选第一项。没有则返回 None，不能写入。
3. 在 wake_leases 写入当前 worker 和 expires = now + ttl。首次 generation 为 1，
   已过期则在原代次上加 1，即使 worker 名字相同。返回包含完整 Intent 的 WakeLease。

仅修改选中任务的租约。用参数化 SQL，不结束事务，不调用远程服务，异常原样传播。
提示：类比 Go 后台消费者。若先对到期任务取 LIMIT 1 再排除有效租约，会漏掉什么？
复盘：旧进程在租约到期后恢复，为什么仅比较 worker 名称不足以防止它提交旧结果？
"""

import sqlite3
from contextlib import closing
from dataclasses import astuple, replace

from .evidence_journal import Intent, create_intents, create_wakeups
from .wake_workers import WakeLease, create_leases, leases

HOOK = "lease_wakeup"


def solve(db: sqlite3.Connection, worker: str, now: int, ttl: int) -> WakeLease | None:
    raise NotImplementedError("TODO LAB-312")


def check():
    a = Intent("a'1", 1, "t'1", "probe", 2, 1)
    b, c = replace(a, run_id="b"), replace(a, run_id="c")
    with closing(sqlite3.connect(":memory:")) as db:
        with db:
            create_intents(db)
            create_wakeups(db)
            create_leases(db)
            db.executemany("INSERT INTO intents VALUES (?,?,?,?,?,?)", [astuple(x) for x in (c, b, a)])
            db.executemany("INSERT INTO wakeups VALUES (?,?,?)",
                           [("gone", a.token, 2), (a.run_id, "old", 3), ("b", b.token, 6),
                            (a.run_id, a.token, 6), ("c", c.token, 5)])
        db.execute("BEGIN IMMEDIATE")
        for now, ttl in ((-1, 1), (True, 2), (1.5, 2), (2, 0), (2, False), (2, -1), (2, 1.5)):
            try:
                solve(db, "甲", now, ttl)
            except ValueError:
                continue
            raise AssertionError("领取时间或租期非法")
        assert solve(db, "甲", 4, 2) is None
        assert solve(db, "甲", 6, 2) == WakeLease(c, "甲", 1, 8)
        assert solve(db, "w'2", 6, 5) == WakeLease(a, "w'2", 1, 11)
        assert solve(db, "乙", 6, 5) == WakeLease(b, "乙", 1, 11)
        changes = db.total_changes
        assert solve(db, "甲", 7, 4) is None and db.total_changes == changes
        assert solve(db, "甲", 8, 2) == WakeLease(c, "甲", 2, 10)
        assert solve(db, "丙", 10, 5) == WakeLease(c, "丙", 3, 15)
        assert leases(db) == ((a.run_id, a.token, "w'2", 1, 11), ("b", b.token, "乙", 1, 11),
                              ("c", c.token, "丙", 3, 15))
        assert db.in_transaction
        db.rollback()
        assert leases(db) == ()
