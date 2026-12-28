"""LAB-313 旧执行者恢复后，还能提交手上的真实回执吗？

外部查询已结束，调用方刚开启 BEGIN IMMEDIATE，now 为此刻的逻辑时间。
表结构见 evidence_journal.create_intents、create_wakeups 和 wake_workers.create_leases。
租约与数据库字段格式合法。now 必须是非负整数，排除 bool，否则先抛 ValueError。

在当前事务内核对以下条件，全部成立才允许写入：
* intents 仍保留与 lease.ticket 六个字段完全一致的登记。
* 同一 (run_id, token) 的 wakeups 存在，且 resume_at <= now。
* 对应 wake_leases 的 worker、generation、expires 均与 lease 相同，且 now < expires。

任一条件不满足返回 fenced，不调用 apply。通过时恰好调用一次 apply(db, lease.ticket)，
原样返回其结果，异常原样传播。使用参数化 SQL。除回调外只读，不续期、不另开连接、
不结束事务。回调可能删除登记并触发级联清理，成功后不要再要求原租约存在。

提示：类比 Java 事务中使用版本号防止过期写入。领取和写入是两次独立的权限判断。
复盘：只在发起远程查询前检查租约，在哪段时间内仍可能发生接管？
"""

import sqlite3
from contextlib import closing
from dataclasses import astuple, replace
from unittest.mock import Mock

from .evidence_journal import Intent, create_intents, create_wakeups
from .wake_workers import WakeLease, create_leases

HOOK = "fence_wakeup"


def solve(db: sqlite3.Connection, lease: WakeLease, now: int, apply) -> str:
    raise NotImplementedError("TODO LAB-313")


def check():
    item = Intent("r'1", 2, "t'1", "probe", 2, 10)
    lease = WakeLease(item, "w'1", 4, 30)
    forbidden = Mock(side_effect=AssertionError("不可执行写入"))
    with closing(sqlite3.connect(":memory:")) as db:
        with db:
            create_intents(db)
            create_wakeups(db)
            create_leases(db)
            db.execute("INSERT INTO intents VALUES (?,?,?,?,?,?)", astuple(item))
            db.execute("INSERT INTO wakeups VALUES (?,?,20)", (item.run_id, item.token))
            db.execute("INSERT INTO wake_leases VALUES (?,?,?,?,?)", (item.run_id, item.token, lease.worker, 4, 30))
        db.execute("BEGIN IMMEDIATE")
        changes = db.total_changes
        for invalid in (True, -1, 21.5):
            try:
                solve(db, lease, invalid, forbidden)
            except ValueError:
                continue
            raise AssertionError("非法逻辑时刻")
        for tick in (19, 30, 31):
            assert solve(db, lease, tick, forbidden) == "fenced"
        for change in (dict(worker="other"), dict(generation=3), dict(expires=31)):
            assert solve(db, replace(lease, **change), 21, forbidden) == "fenced"
        for change in (dict(run_id="other"), dict(token="new"), dict(seq=3), dict(tool="log"),
                       dict(cost=1), dict(opened=11)):
            stale = replace(lease, ticket=replace(item, **change))
            assert solve(db, stale, 21, forbidden) == "fenced"
        apply = Mock(return_value="unknown")
        assert solve(db, lease, 20, apply) == "unknown"
        apply.assert_called_once_with(db, item)
        assert db.in_transaction and db.total_changes == changes
        error = sqlite3.IntegrityError("结算失败")
        try:
            solve(db, lease, 29, Mock(side_effect=error))
        except sqlite3.IntegrityError as exc:
            assert exc is error and db.in_transaction
        else:
            raise AssertionError("必须传播结算异常")
        for table in ("wakeups", "wake_leases", "intents"):
            db.execute("SAVEPOINT missing")
            db.execute(f"DELETE FROM {table}")
            assert solve(db, lease, 21, forbidden) == "fenced"
            db.execute("ROLLBACK TO missing")
            db.execute("RELEASE missing")
