"""LAB-327 人工裁决后，哪些字段可以回到 Agent 的诊断上下文？

db 为已开启的只读快照。ticket 是可信任务记录，options 是工具名唯一的当前目录。
reply_rulings 中的记录由 LAB-325 校验后写入。按以下条件生成一条 Finding，
任一条件不满足都返回 None，不输出审核人、理由、调用 token 或另一份回执。

* 目录中存在 ticket.tool，仍获授权且只读，单价等于 ticket.cost，目标 trace
  等于请求 trace。采集源只取目录里的 target.origin。
* 按 (run_id, seq) 找到裁决，前六字段完全匹配 ticket。按 first 或 rival 选择
  相应的 ended 和 kind，时间必须是大于 opened 的整数，kind 限于四种合法结果
  drop、rule、pass、timeout。未知选择也要拒绝。
* 同一键的 receipts 必须等于 ticket 六字段加选中结果的 ended 和 kind。
  settlements 必须匹配工具、tries=1、选中时间、status=ok、选中类型。
  staged_replies 和 reply_conflicts 均不得残留该键。该运行若仍有 intents，
  必须是更大序号且 token 不同。忽略其他运行的记录。
* 返回 Finding(trace, 目录采集源, 实际选中类型)。不自行归因。用参数化 SQL，
  不结束事务，数据库异常原样传播。

提示：类比 Go 用专门的响应结构体限制对外字段。工具目标与实际结果可能相反。
复盘：为何审核人选择 pass 并不意味着已经证实网络完全正常？
"""

import sqlite3
from contextlib import closing
from dataclasses import astuple, replace

from .evidence_journal import PROBE_INTENT, Intent, create_intents, create_journal
from .reply_staging import Ruling, create_conflicts, create_rulings
from .report_verdict import Check, Finding, PROBE
from .restart_fixture import create_staged
from .wake_workers import create_receipts

HOOK = "project_ruling"


def solve(db: sqlite3.Connection, ticket: Intent, trace: str, options: tuple[Check, ...]) -> Finding | None:
    raise NotImplementedError("TODO LAB-327")


def check():
    t = replace(PROBE_INTENT, run_id="u'5", seq=3, token="private")
    option = replace(PROBE, target=Finding("q", "edge", "drop"))
    ruling = Ruling(t, 30, "timeout", 32, "rule", "内部审核", "first", "不要复制备注")
    with closing(sqlite3.connect(":memory:")) as db:
        for create in (create_journal, create_intents, create_staged, create_receipts, create_conflicts, create_rulings):
            create(db)
        db.execute("INSERT INTO receipts VALUES (?,?,?,?,?,?,?,?)", (*astuple(t), 30, "timeout"))
        db.execute("INSERT INTO settlements VALUES (?,?,?,?,?,?,?)", (t.run_id, 3, t.tool, 1, 30, "ok", "timeout"))
        db.execute("INSERT INTO staged_replies VALUES (?,?,?,?,?,?,?,?)", ("other", *astuple(t)[1:], 30, "timeout"))

        def read(options=(option,), trace="q"):
            db.execute("PRAGMA query_only=ON")
            try:
                result = solve(db, t, trace, options)
                assert db.in_transaction
                return result
            finally:
                db.execute("PRAGMA query_only=OFF")

        assert read() is None
        db.execute("INSERT INTO reply_rulings VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", ruling.fields())
        expected = Finding("q", "edge", "timeout")
        assert read() == expected
        assert read(()) is None and read(trace="old") is None
        for bad in (replace(option, read_only=False), replace(option, allowed=False), replace(option, cost=99)):
            assert read((bad,)) is None
        db.execute("SAVEPOINT valid")
        for sql in ("DELETE FROM receipts", "UPDATE receipts SET token='foreign'", "DELETE FROM settlements",
                    "UPDATE settlements SET tries=2", "UPDATE settlements SET ended=31",
                    "UPDATE settlements SET status='withdrawn'", "UPDATE settlements SET kind='rule'",
                    "INSERT INTO staged_replies SELECT * FROM receipts",
                    "INSERT INTO reply_conflicts SELECT * FROM receipts"):
            db.execute(sql)
            assert read() is None, sql
            db.execute("ROLLBACK TO valid")
        db.execute("INSERT INTO intents VALUES (?,?,?,?,?,?)", astuple(t))
        assert read() is None
        db.execute("UPDATE intents SET seq=4")
        assert read() is None
        db.execute("UPDATE intents SET token='next'")
        assert read() == expected
