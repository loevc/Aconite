"""LAB-52 · 一张批准单只能消费一次。

运行时已验证人工决定和当前授权，调用方已开启 SQLite 写事务。见 approval.REVIEWS。
仅在库中存在与 ticket 全字段匹配的记录、used 为 0 且 now 严格小于 expires 时，
把 used 改成 1 并返回 True。任何条件不满足返回 False，不写其他行。
使用一条参数化 UPDATE，不提交或回滚。调用方会在同一事务把报告放入发件箱。
提示　对照抢占任务的条件更新。注意审批单号和业务工单号是不同字段。
复盘　为何不能先提交 used，再在另一个事务写入 outbox？
"""

from dataclasses import replace
import sqlite3

from src.aconite.runtime.human import Ticket

from .approval import REVIEWS, register
from .outbox import store

HOOK = "consume"


def solve(db: sqlite3.Connection, ticket: Ticket, now: float) -> bool:
    raise NotImplementedError("TODO LAB-52")


def check():
    ticket = Ticket("r'1", "DB-7", 2, "lin", '{"text":"ok"}', 20)
    with store() as db:
        db.executescript(REVIEWS)
        register(db, ticket)
        register(db, replace(ticket, id="other", key="DB-8"))
        db.execute("BEGIN IMMEDIATE")
        before = db.total_changes
        for change in ({"id": "other"}, {"key": "B"}, {"version": 3}, {"reviewer": "x"},
                       {"payload": "{}"}, {"expires": 21}):
            assert solve(db, replace(ticket, **change), 15) is False, change
        assert solve(db, ticket, 20) is False, "过期边界"
        assert db.total_changes == before, "失败不改动数据"
        assert solve(db, ticket, 19) is True, "首次消费"
        assert solve(db, ticket, 19) is False, "重复消费"
        assert db.total_changes == before + 1, "只更新一行一次"
        assert db.in_transaction, "保留上层事务"
        db.rollback()
        db.execute("BEGIN IMMEDIATE")
        assert solve(db, ticket, 19) is True, "上次回滚后可重试"
        assert db.execute("SELECT used FROM reviews WHERE id='other'").fetchone() == (0,), "隔离审批单"
