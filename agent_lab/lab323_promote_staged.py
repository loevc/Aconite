"""LAB-323 两名恢复者都看到了 retry，如何安全地把暂存转为正式凭据？

调用方已开启 BEGIN IMMEDIATE，并由 LAB-313 在同一事务核对租约。ticket 和 reply
是 LAB-322 从先前只读快照恢复的合法对象。现在必须重新读取可变的数据库状态。

1. 用 (run_id, seq) 定位。staged_replies 必须等于 ticket 六字段加上 reply 的
   ended、kind，且 receipts 和 settlements 都没有目标行。否则返回 "review"，
   不写入、不调用 settle。忽略其他运行和序号。两张凭据表的列顺序完全相同。
2. 通过后调用一次 settle(db, ticket, reply)，即 LAB-309。它负责写结算、删除登记。
   只有返回 "settled" 才继续。其余状态原样返回，保留暂存。
3. 成功时插入对应 receipts，再删除本次暂存，返回 "settled"。使用参数化 SQL，
   不覆盖已有记录，不提交、不回滚、不重发查询。所有异常原样传播给事务持有者。

提示：类比 Java 同一事务中的多次 DAO 调用，检查哪些表会由触发器自动清理。
复盘：如果先提交结算再删除暂存，两个动作之间进程退出，LAB-322 会看到什么？
"""

import sqlite3
from collections.abc import Callable
from contextlib import closing
from dataclasses import astuple, replace
from unittest.mock import Mock

from .evidence_journal import PROBE_INTENT, PROBE_RESULT, CallResult, Intent, create_journal
from .restart_fixture import create_staged
from .wake_workers import create_receipts

HOOK = "promote_staged"


def solve(db: sqlite3.Connection, ticket: Intent, reply: CallResult,
          settle: Callable[[sqlite3.Connection, Intent, CallResult], str]) -> str:
    raise NotImplementedError("TODO LAB-323")


def check():
    ticket = replace(PROBE_INTENT, run_id="quoted'run", seq=7, token="next")
    reply = replace(PROBE_RESULT, run_id=ticket.run_id, token=ticket.token, ended=35, kind="rule")
    mark = (*astuple(ticket), reply.ended, reply.kind)
    other = ("other", *mark[1:])
    earlier = (ticket.run_id, 6, *mark[2:])
    for state in ("missing", "changed", "token", "receipt", "logged", "stale", "settled", "error"):
        with closing(sqlite3.connect(":memory:")) as db:
            for create in (create_journal, create_receipts, create_staged):
                create(db)
            db.executemany("INSERT INTO staged_replies VALUES (?,?,?,?,?,?,?,?)", [other, earlier])
            if state != "missing":
                record = {"changed": (*mark[:-1], "pass"), "token": (*mark[:2], "old", *mark[3:])}.get(state, mark)
                db.execute("INSERT INTO staged_replies VALUES (?,?,?,?,?,?,?,?)", record)
            if state == "receipt":
                db.execute("INSERT INTO receipts VALUES (?,?,?,?,?,?,?,?)", mark)
            if state == "logged":
                db.execute("INSERT INTO settlements VALUES (?,?,?,?,?,?,?)",
                           (ticket.run_id, 7, ticket.tool, 1, 35, "ok", "rule"))
            db.commit()
            db.execute("BEGIN IMMEDIATE")
            changes = db.total_changes
            fault = OSError("结算失败")
            settle = Mock(return_value=state, side_effect=fault if state == "error" else None)
            try:
                result = solve(db, ticket, reply, settle)
            except OSError as exc:
                assert state == "error" and exc is fault
            else:
                assert state != "error"
                assert result == (state if state in ("settled", "stale") else "review")
            if state in ("settled", "stale", "error"):
                settle.assert_called_once_with(db, ticket, reply)
            else:
                settle.assert_not_called()
            assert db.in_transaction
            if state == "settled":
                assert set(db.execute("SELECT * FROM staged_replies")) == {other, earlier}
                assert list(db.execute("SELECT * FROM receipts")) == [mark]
            else:
                assert db.total_changes == changes
