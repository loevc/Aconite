"""LAB-326 怎样让一次人工裁决与结算一起生效，同时保留外层事务？

调用方已开启 BEGIN IMMEDIATE，核对租约和登记。request 是之前读到的合法裁决。
按 (run_id, seq) 在当前事务核对 reply_rulings 全部字段和两份原始证据，
staged_replies 对应 first，reply_conflicts 对应 rival。缺失或任一字段变化时
返回 review，不写入、不调用 promote。表结构见 reply_staging.py。

核对通过后，只移除目标冲突行，将目标暂存调整为裁决选中的证据。保留不可变
裁决记录。用选中的 ended、kind 及原登记身份重建 CallResult，调用一次
promote(db, request.ticket, reply)，它封装 LAB-323，负责最终结算和清理暂存。

仅 settled 保留本次变更。其他返回值原样返回，异常原样传播，两种情况都要先
撤销本次变更（包括回调的部分写入）。调用方可能捕获异常继续提交其他工作。
使用参数化 SQL 和局部保存点，退出前释放保存点，不得结束外层事务。

提示：类比 JDBC Savepoint。ROLLBACK TO 后保存点还在吗？
复盘：为何审核人签过的两份原始证据仍需在获得写锁后再次核对？
"""

import sqlite3
from collections.abc import Callable
from contextlib import closing
from dataclasses import astuple, replace

from .evidence_journal import PROBE_INTENT, PROBE_RESULT, CallResult, Intent, create_journal
from .reply_staging import Ruling, create_conflicts, create_rulings, evidence
from .restart_fixture import create_staged
from .wake_workers import create_receipts

HOOK = "apply_ruling"


def solve(db: sqlite3.Connection, request: Ruling,
          promote: Callable[[sqlite3.Connection, Intent, CallResult], str]) -> str:
    raise NotImplementedError("TODO LAB-326")


def check():
    t = replace(PROBE_INTENT, run_id="test'7", seq=5)
    first, rival = (*astuple(t), 26, "pass"), (*astuple(t), 29, "rule")
    for choice, outcome in (("first", "settled"), ("rival", "settled"), ("rival", "stale"),
                            ("first", "error"), ("rival", "changed"), ("first", "missing")):
        request = Ruling(t, 26, "pass", 29, "rule", "甲", choice, "复核")
        with closing(sqlite3.connect(":memory:")) as db:
            for create in (create_journal, create_staged, create_receipts, create_conflicts, create_rulings):
                create(db)
            db.execute("CREATE TABLE notes(value TEXT)")
            db.execute("INSERT INTO staged_replies VALUES (?,?,?,?,?,?,?,?)", first)
            db.execute("INSERT INTO reply_conflicts VALUES (?,?,?,?,?,?,?,?)", rival)
            other = (t.run_id, 4, *rival[2:])
            db.execute("INSERT INTO reply_conflicts VALUES (?,?,?,?,?,?,?,?)", other)
            if outcome != "missing":
                saved = replace(request, reason="已变更") if outcome == "changed" else request
                db.execute("INSERT INTO reply_rulings VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", saved.fields())
            db.commit()
            db.execute("BEGIN IMMEDIATE")
            db.execute("INSERT INTO notes VALUES ('outer')")
            before = evidence(db)
            chosen = first if choice == "first" else rival
            calls = []
            fault = OSError("写入中断")

            def promote(conn, ticket, reply):
                assert conn is db and ticket == t and db.in_transaction
                assert reply == replace(PROBE_RESULT, run_id=t.run_id, ended=chosen[-2], kind=chosen[-1])
                assert evidence(db) == ((chosen,), (other,), ())
                calls.append(reply)
                db.execute("INSERT INTO notes VALUES ('inner')")
                if outcome == "error":
                    raise fault
                return outcome

            skipped = outcome in ("missing", "changed")
            try:
                result = solve(db, request, promote)
            except OSError as exc:
                assert outcome == "error" and exc is fault
            else:
                assert outcome != "error" and result == ("review" if skipped else outcome)
            assert db.in_transaction and len(calls) == int(not skipped)
            if outcome != "settled":
                assert evidence(db) == before
            assert list(db.execute("SELECT * FROM notes")) == [("outer",)] + ([("inner",)] if outcome == "settled" else [])
