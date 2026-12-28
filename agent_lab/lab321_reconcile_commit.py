"""LAB-321 提交确认丢失，哪份证据允许 Agent 停止重试？

原连接已关闭。调用方用新连接开启只读事务，ticket 和 reply 已按 LAB-309 核验。
参见 evidence_journal 的 settlements、intents 和 wake_workers 的 receipts。
后者与结算同事务写入，依次保存 ticket 六个字段以及 reply.ended、reply.kind。

只核对目标 (run_id, seq) 的结算和凭据，以及该 run_id 当前的登记。
1. confirmed：凭据完整匹配，结算也与 LAB-309 预期逐字段相符（tries=1，
   status=ok）。该运行没有登记，或登记已前进到更大序号且 token 不同。
2. retry：两条记录都不存在，且当前登记与 ticket 完全相同。只允许复用原回执
   再进入带租约检查的结算流程，是否仍有权写入由 LAB-313 判断。
3. 其余情况一律 review。即便输出内容相同，也不能用旧日志猜测调用身份。

仅使用参数化查询，不能修改数据库、管理事务、重发工具或吞掉数据库错误。
提示：类比 JDBC commit 后连接断开，先写一张证据组合表，再考虑查询方式。
复盘：为什么当前登记已经消失、或者旧租约已过期，都不能单独证明结算成功？
"""

import sqlite3
from contextlib import closing
from dataclasses import astuple, replace

from .evidence_journal import (PROBE_INTENT, PROBE_RESULT, CallResult, Intent,
                               create_intents, create_journal)
from .wake_workers import create_receipts

HOOK = "reconcile_commit"


def solve(db: sqlite3.Connection, ticket: Intent, reply: CallResult) -> str:
    raise NotImplementedError("TODO LAB-321")


def check():
    t = replace(PROBE_INTENT, run_id="run'42", seq=7, token="key'7")
    r = replace(PROBE_RESULT, run_id=t.run_id, token=t.token, ended=29, kind="rule")
    receipt = (*astuple(t), r.ended, r.kind)
    row = (t.run_id, t.seq, t.tool, 1, r.ended, "ok", r.kind)
    later = replace(t, seq=8, token="next")
    cases = [
        (None, receipt, row, "confirmed"), (later, receipt, row, "confirmed"),
        (t, None, None, "retry"), (None, None, None, "review"),
        (replace(t, cost=99), None, None, "review"), (t, receipt, row, "review"),
        (replace(t, seq=8), receipt, row, "review"), (None, None, row, "review"),
        (None, receipt, None, "review"), (t, receipt, None, "review"),
        (None, (*receipt[:2], "other", *receipt[3:]), row, "review"),
        (None, (*receipt[:-1], "pass"), row, "review"),
        (None, receipt, (*row[:3], 2, *row[4:]), "review"),
        (None, receipt, (*row[:4], 28, *row[5:]), "review"),
    ]
    for current, mark, saved, expected in cases:
        with closing(sqlite3.connect(":memory:")) as db:
            create_intents(db)
            create_journal(db)
            create_receipts(db)
            db.execute("INSERT INTO intents VALUES (?,?,?,?,?,?)", astuple(PROBE_INTENT))
            db.execute("INSERT INTO settlements VALUES (?,?,?,?,?,?,?)", (t.run_id, 6, *row[2:]))
            db.execute("INSERT INTO receipts VALUES (?,?,?,?,?,?,?,?)", ("other", *receipt[1:]))
            if current:
                db.execute("INSERT INTO intents VALUES (?,?,?,?,?,?)", astuple(current))
            if mark:
                db.execute("INSERT INTO receipts VALUES (?,?,?,?,?,?,?,?)", mark)
            if saved:
                db.execute("INSERT INTO settlements VALUES (?,?,?,?,?,?,?)", saved)
            db.commit()
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN")
            assert solve(db, t, r) == expected, (current, mark, saved, expected)
            assert db.in_transaction
