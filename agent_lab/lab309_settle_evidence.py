"""LAB-309 两个恢复者拿到同一份回执，谁可以清除登记并扣费？

调用方已按 (run_id, token) 查询模拟工具，再开启 BEGIN IMMEDIATE。ticket 是查询前
读到的 Intent，表结构见 evidence_journal。数据库历史合法，当前在途登记若存在，
其 seq 与预算已经在登记时核验。本题仅结算一次实际调用，不包含内部重试。

1. 先检查库中该运行的当前登记。不存在或与 ticket 任一字段不同，返回 stale。
   即使旧回执为空也优先判断登记。不能清除后来接管的登记。
2. reply 为 None 表示工具暂时无法确认，返回 unknown。否则 run_id、token、tool
   必须一致，ended 必须是大于 opened 的整数（排除 bool），kind 只接受
   drop、rule、pass、timeout。不满足返回 mismatch。以上返回均不得写入。
3. 合法时向 settlements 追加 ticket 对应的结算，tries 固定为 1，status 为 ok，
   ended 和 kind 取实际回执。删除匹配的登记，返回 settled。两次写入共用传入的连接。

使用参数化 SQL，异常原样传播，不能提交、回滚、关闭连接或发起工具调用。
提示：类比 Java 服务在远程查询后进入本地事务，锁只能保护拿锁之后的状态。
复盘：为什么丢失本地提交确认后得到 stale，仍要回放结算才能知道最终结果？
"""

import sqlite3
from contextlib import closing
from dataclasses import astuple, replace

from .evidence_journal import CallResult, Intent, create_intents, create_journal, ledger

HOOK = "settle_evidence"


def solve(db: sqlite3.Connection, ticket: Intent, reply: CallResult | None) -> str:
    raise NotImplementedError("TODO LAB-309")


def check():
    ticket = Intent("r'1", 1, "t'1", "probe", 3, 0)
    other = replace(ticket, run_id="other")
    reply = CallResult(ticket.run_id, ticket.token, ticket.tool, 5, "timeout")
    with closing(sqlite3.connect(":memory:")) as db:
        create_journal(db)
        create_intents(db)
        with db:
            db.executemany("INSERT INTO intents VALUES (?,?,?,?,?,?)", [astuple(ticket), astuple(other)])
        db.execute("BEGIN IMMEDIATE")
        initial = ledger(db)
        for change in (dict(run_id="missing"), dict(seq=2), dict(token="later"), dict(tool="other"),
                       dict(cost=4), dict(opened=1)):
            stale = replace(ticket, **change)
            assert solve(db, stale, None) == "stale"
            assert solve(db, stale, reply) == "stale"
        assert solve(db, ticket, None) == "unknown"
        for change in (dict(run_id="other"), dict(token="wrong"), dict(tool="other"), dict(ended=True),
                       dict(ended=0), dict(ended=2.5), dict(kind="unknown")):
            assert solve(db, ticket, replace(reply, **change)) == "mismatch"
        assert ledger(db) == initial and db.in_transaction
        assert solve(db, ticket, reply) == "settled"
        assert solve(db, ticket, reply) == "stale"
        row = (ticket.run_id, 1, ticket.tool, 1, 5, "ok", "timeout")
        assert ledger(db) == ((astuple(other),), (row,)) and db.in_transaction
        db.rollback()
        assert ledger(db) == initial
