"""LAB-324 工具回执重复到达，甚至自相矛盾，第一份证据该如何保存？

调用方已开启 BEGIN IMMEDIATE，并在当前事务核对租约及登记。ticket 可信。
staged_replies、reply_conflicts、receipts 的列顺序均为 ticket 六字段加 ended、kind。
按以下优先级处理，每条路径只做规定的写入。

1. reply 的 run_id、token、tool 必须匹配 ticket。ended 是大于 opened 的整数，
   排除 bool。kind 只接受 drop、rule、pass、timeout。不满足返回 mismatch。
2. 按 (run_id, seq) 检查。有冲突记录、最终凭据或结算记录时返回 review。
3. 尚无暂存时插入 staged_replies，返回 staged。已有暂存的前六字段若与 ticket
   不符则返回 review。完全相同的回执返回 duplicate，不触发更新。
4. 同一登记的 ended 或 kind 不一致时，将新到的证据插入 reply_conflicts，
   返回 conflict。保留原暂存，禁止覆盖。重放时遵守第 2 条。

只用参数化 SQL。禁止改动其他记录、结算、调用工具、结束事务或吞掉异常。
提示：类比 Java 消费者处理重复投递，主键唯一性可以保证什么，不能保证什么？
复盘：若只在内存记下冲突，进程重启后 LAB-323 会读到什么？
"""

import sqlite3
from contextlib import closing
from dataclasses import astuple, replace

from .evidence_journal import PROBE_INTENT, PROBE_RESULT, CallResult, Intent, create_journal
from .reply_staging import create_conflicts, evidence
from .restart_fixture import create_staged
from .wake_workers import create_receipts

HOOK = "stage_reply"


def solve(db: sqlite3.Connection, ticket: Intent, reply: CallResult) -> str:
    raise NotImplementedError("TODO LAB-324")


def check():
    t = replace(PROBE_INTENT, run_id="run'9", token="call'4", seq=4)
    r = replace(PROBE_RESULT, run_id=t.run_id, token=t.token, kind="timeout")
    mark = (*astuple(t), r.ended, r.kind)
    with closing(sqlite3.connect(":memory:")) as db:
        for create in (create_journal, create_staged, create_receipts, create_conflicts):
            create(db)
        db.execute("INSERT INTO receipts VALUES (?,?,?,?,?,?,?,?)", ("other", *mark[1:]))
        db.execute("INSERT INTO reply_conflicts VALUES (?,?,?,?,?,?,?,?)", (t.run_id, 3, *mark[2:]))
        db.commit()
        db.execute("BEGIN IMMEDIATE")

        def expect(reply, status, writes=0):
            changes = db.total_changes
            assert solve(db, t, reply) == status, (reply, status)
            assert db.in_transaction and db.total_changes == changes + writes

        for bad in ({"run_id": "bad"}, {"token": "old"}, {"tool": "other"}, {"kind": "invalid"},
                    {"ended": t.opened}, {"ended": 25.5}, {"ended": True}):
            expect(replace(r, **bad), "mismatch")
        db.execute("SAVEPOINT baseline")
        for table in ("receipts", "staged_replies"):
            db.execute(f"INSERT INTO {table} VALUES (?,?,?,?,?,?,?,?)", (*mark[:2], "old", *mark[3:]))
            expect(r, "review")
            db.execute("ROLLBACK TO baseline")
        db.execute("INSERT INTO settlements VALUES (?,?,?,?,?,?,?)", (t.run_id, 4, t.tool, 1, 26, "ok", "timeout"))
        expect(r, "review")
        db.execute("ROLLBACK TO baseline")
        for rival in (replace(r, ended=27), replace(r, kind="rule")):
            expect(r, "staged", 1)
            expect(r, "duplicate")
            expect(rival, "conflict", 1)
            expect(r, "review")
            expect(replace(r, token="wrong"), "mismatch")
            staged, conflicts, receipts = evidence(db)
            assert staged == (mark,) and receipts == (("other", *mark[1:]),)
            assert conflicts == ((t.run_id, 3, *mark[2:]), (*astuple(t), rival.ended, rival.kind))
            db.execute("ROLLBACK TO baseline")
