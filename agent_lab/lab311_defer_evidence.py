"""LAB-311 进程重启后，如何保留服务端要求的最早续查时刻？

调用方已开启 BEGIN IMMEDIATE。表结构见 evidence_journal.create_intents 和
create_wakeups。ticket 为查询前读取的登记，result 来自 LAB-310，times 已校验。

1. 只接受 reason 为 limit 或 deadline 的暂停结果。resume_at 必须是非负整数
   （排除 bool），不早于 ticket.opened。若 times 非空，还须至少比最后一次查询晚
   2 刻。条件不满足先抛 ValueError，即使登记已过期。零次查询也可以安排续查。
2. 当前 intents 中不存在与 ticket 六个字段全部一致的登记，返回 stale，不写入。
3. 以 (run_id, token) 保存绝对时刻。无记录时插入；新时刻严格晚于原值时更新。
   两种写入均返回 saved。相同或更早返回 kept，不写入。不得影响其他调用。

使用参数化 SQL，不执行查询工具、不结束事务、不修改登记或结算，数据库异常原样传播。
提示：类比 Java 延迟队列。两条建议都规定“不得早于”，考虑怎样同时满足它们。
复盘：为什么读取到期任务不代表已经获得独占执行权？
"""

import sqlite3
from contextlib import closing
from dataclasses import astuple, replace

from .evidence_journal import Intent, PollResult, create_intents, create_wakeups, wakeups

HOOK = "defer_evidence"


def solve(db: sqlite3.Connection, ticket: Intent, result: PollResult) -> str:
    raise NotImplementedError("TODO LAB-311")


def check():
    item = Intent("a'1", 2, "x'2", "probe", 3, 10)
    other = replace(item, run_id="b")
    early = PollResult("limit", (), 10)
    late = PollResult("deadline", (11, 14), 16)
    with closing(sqlite3.connect(":memory:")) as db:
        create_intents(db)
        create_wakeups(db)
        with db:
            db.executemany("INSERT INTO intents VALUES (?,?,?,?,?,?)", [astuple(item), astuple(other)])
        db.execute("BEGIN IMMEDIATE")
        stale = replace(item, token="old")
        for bad in (PollResult("settled", (), 15), PollResult("limit", ()),
                    replace(early, resume_at=True), replace(early, resume_at=12.5),
                    replace(early, resume_at=9), replace(late, resume_at=15)):
            try:
                solve(db, stale, bad)
            except ValueError:
                continue
            raise AssertionError("暂停原因和续查时间应先校验")
        assert solve(db, item, early) == "saved"
        assert solve(db, other, early) == "saved"
        assert solve(db, item, late) == "saved"
        changes = db.total_changes
        for change in (dict(run_id="missing"), dict(seq=3), dict(token="old"), dict(tool="new"),
                       dict(cost=2), dict(opened=11)):
            assert solve(db, replace(item, **change), late) == "stale"
        assert solve(db, item, late) == "kept"
        assert solve(db, item, early) == "kept"
        assert db.in_transaction and db.total_changes == changes
        assert wakeups(db) == ((item.run_id, item.token, 16), (other.run_id, other.token, 10))
        db.rollback()
        assert wakeups(db) == ()
