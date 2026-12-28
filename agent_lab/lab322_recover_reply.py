"""LAB-322 进程退出后，能否用磁盘证据重建回执？

调用方从独立的任务记录提供原 ticket，并开启只读事务。staged_replies 和
receipts 的列顺序相同，前六列是 Intent，最后两列是 ended、kind。先单独提交
暂存，再用同一结算事务写凭据、写结算、移除登记及暂存。表定义见 restart_fixture
和 wake_workers。按 (run_id, seq) 查找，忽略其他任务。

* 两处都有记录，即使内容相同也返回 ("review", None)。两处都没有时，仅在
  当前登记与 ticket 完全一致且目标结算不存在时返回 ("lookup", None)，
  代表稍后只读补查原工具结果。其他情况均需 review。
* 只有一份记录时，六个登记字段必须全匹配，ended 为大于 opened 的整数，
  kind 为 drop、rule、pass 或 timeout。否则 review，不调用核对函数。
* 从合格记录重建 CallResult，在同一连接上调用一次 reconcile(db, ticket, reply)。
  暂存且判定 retry 时返回 ("retry", reply)，凭据且判定 confirmed 时返回
  ("confirmed", None)。所有其他组合均返回 ("review", None)。

只用参数化查询，保留事务，异常原样传播，不调用工具。retry 仍需后续租约复核。
提示：类比 Go 服务重启后从本地日志重建结构体，别把缺失数据当作零值。
复盘：为什么暂存和最终结算必须有两个不同的提交点？
"""

import sqlite3
from collections.abc import Callable
from contextlib import closing
from dataclasses import astuple, replace
from unittest.mock import Mock

from .evidence_journal import (PROBE_INTENT, PROBE_RESULT, CallResult, Intent,
                               create_intents, create_journal)
from .restart_fixture import create_staged
from .wake_workers import create_receipts

HOOK = "recover_reply"


def solve(db: sqlite3.Connection, ticket: Intent,
          reconcile: Callable[[sqlite3.Connection, Intent, CallResult], str]) -> tuple[str, CallResult | None]:
    raise NotImplementedError("TODO LAB-322")


def check():
    t = replace(PROBE_INTENT, run_id="run'5", seq=4, token="other")
    r = replace(PROBE_RESULT, run_id=t.run_id, token=t.token, ended=41, kind="timeout")
    row = (*astuple(t), r.ended, r.kind)

    def probe(stage=None, receipt=None, verdict=None, current=t, settled=False):
        with closing(sqlite3.connect(":memory:")) as db:
            for create in (create_intents, create_journal, create_receipts, create_staged):
                create(db)
            db.execute("INSERT INTO receipts VALUES (?,?,?,?,?,?,?,?)", (t.run_id, 3, *row[2:]))
            db.execute("INSERT INTO staged_replies VALUES (?,?,?,?,?,?,?,?)", ("else", *row[1:]))
            if stage:
                db.execute("INSERT INTO staged_replies VALUES (?,?,?,?,?,?,?,?)", stage)
            if receipt:
                db.execute("INSERT INTO receipts VALUES (?,?,?,?,?,?,?,?)", receipt)
            if current:
                db.execute("INSERT INTO intents VALUES (?,?,?,?,?,?)", astuple(current))
            if settled:
                db.execute("INSERT INTO settlements VALUES (?,?,?,?,?,?,?)",
                           (t.run_id, t.seq, t.tool, 1, r.ended, "ok", r.kind))
            db.commit()
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN")
            callback = Mock(return_value=verdict)
            result = solve(db, t, callback)
            if verdict is None:
                callback.assert_not_called()
            else:
                callback.assert_called_once_with(db, t, r)
            assert db.in_transaction
            return result

    review = ("review", None)
    assert probe() == ("lookup", None)
    assert probe(current=None) == review
    assert probe(current=replace(t, cost=99)) == review
    assert probe(settled=True) == review
    assert probe(row, row) == review
    for invalid in ((*row[:2], "wrong", *row[3:]), (*row[:-2], t.opened, r.kind),
                    (*row[:-2], 32.5, r.kind), (*row[:-1], "unknown")):
        assert probe(stage=invalid) == review
        assert probe(receipt=invalid) == review
    assert probe(stage=row, verdict="retry") == ("retry", r)
    assert probe(receipt=row, verdict="confirmed", current=None, settled=True) == ("confirmed", None)
    assert probe(stage=row, verdict="confirmed") == review
    assert probe(receipt=row, verdict="retry") == review
    assert probe(stage=row, verdict="review") == review
