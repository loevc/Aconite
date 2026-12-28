"""LAB-314 长查询仍在执行，心跳怎样延长租期而不复活旧租约？

调用方已开启 BEGIN IMMEDIATE。lease 格式合法。now 是非负整数，ttl 是正整数，
ceiling 是本次持有期间固定的绝对上限，必须是整数且不小于 lease.expires。
三个参数均排除 bool。参数错误先抛 ValueError。

只调用一次 LAB-313 的 fence(db, lease, now, apply)，即使预计无需延长也要复核。
fence 返回 fenced 时返回 None。所有写入只能在它放行的 apply(conn, ticket) 内进行。

* 以 now 为起点申请 ttl 个时间单位，不能超过 ceiling。若新到期时刻不晚于原值，
  回调不写库并返回 kept，solve 返回原租约。
* 否则只更新 wake_leases 中目标行的 expires，回调返回 renewed，solve 返回更新后的
  WakeLease。保持原 ticket、worker 和 generation，不能修改其他调用。

表结构见 wake_workers.create_leases。使用参数化 SQL，不结束事务，不执行远程请求。
回调与数据库异常原样传播。提示：类比 Java 定时心跳，区分租约代次和到期时间。
复盘：续租后代次没有改变，为什么已经发出的查询仍需使用更新后的快照结算？
"""

import sqlite3
from contextlib import closing
from dataclasses import replace
from unittest.mock import Mock

from .evidence_journal import PROBE_INTENT, create_intents
from .wake_workers import WakeLease, create_leases, leases

HOOK = "renew_wakeup"


def solve(db: sqlite3.Connection, lease: WakeLease, now: int, ttl: int, ceiling: int, fence) -> WakeLease | None:
    raise NotImplementedError("TODO LAB-314")


def check():
    ticket = replace(PROBE_INTENT, run_id="r'1", token="t'1")
    old = WakeLease(ticket, "甲", 3, 40)
    with closing(sqlite3.connect(":memory:")) as db:
        create_intents(db)
        create_leases(db)
        with db:
            db.executemany("INSERT INTO wake_leases VALUES (?,?,?,?,?)",
                           [(ticket.run_id, ticket.token, "甲", 3, 40), ("x", ticket.token, "甲", 3, 40),
                            (ticket.run_id, "z", "乙", 1, 55)])
        db.execute("BEGIN IMMEDIATE")
        before = leases(db)
        forbidden = Mock(side_effect=AssertionError("非法参数不能复核"))
        for args in ((-1, 2, 50), (True, 2, 50), (35, 0, 50), (35, True, 50), (35, 2, 39), (35, 2, 50.5)):
            try:
                solve(db, old, *args, forbidden)
            except ValueError:
                continue
            raise AssertionError("参数无效")
        denied = Mock(return_value="fenced")
        assert solve(db, old, 35, 10, 50, denied) is None
        denied.assert_called_once()
        assert leases(db) == before

        def allow(conn, lease, tick, apply):
            assert conn is db and lease == old and tick == 35 and leases(db) == before
            status = apply(conn, ticket)
            assert status == ("kept" if leases(db) == before else "renewed")
            return status

        for ttl, cap, end in ((3, 50, 40), (5, 50, 40), (12, 40, 40), (8, 50, 43), (20, 48, 48)):
            db.execute("SAVEPOINT sample")
            changes = db.total_changes
            fence = Mock(side_effect=allow)
            assert solve(db, old, 35, ttl, cap, fence) == replace(old, expires=end)
            fence.assert_called_once()
            assert db.total_changes - changes == int(end > 40)
            assert leases(db) == ((*before[0][:-1], end), *before[1:])
            assert db.in_transaction
            db.execute("ROLLBACK TO sample")
            db.execute("RELEASE sample")
