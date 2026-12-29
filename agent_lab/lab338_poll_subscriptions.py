"""LAB-338 多工单订阅如何用一条 SQL 找出需要重新调度的窗口？

db 是调度器开启的只读快照，batch 最多 32 项，身份、授权代次和证据版本可信。
先验证批次大小及全部 seen（非负整数，排除 bool），非法时不查询并抛 ValueError。
空批次直接返回 ()。非空批次在原连接上只执行一条参数化查询，限定目标租户、
读者、工单，不扫描返回整个库，也不读取回答正文。表结构见 answer_signals.prepare。

逐项按以下优先级生成事件，返回由 (原始零基下标, 状态) 组成的 tuple，按输入顺序：
1. answer_grants 缺失、未启用、epoch 或 version 不匹配时为 stale。
2. 对授权有效项，answer_changes 行缺失、revision 非整数或小于 seen 时为 reset。
3. revision 大于 seen 时为 changed。相等时省略该项。

即使多个窗口订阅同一范围也要独立判断，保留重复事件。不得读写其他数据、
结束事务或吞掉数据库异常。事件只供内部调度，后续读取必须重新授权。
提示：类比 Go 批量加载的 N+1 问题。可用 VALUES 构造带下标的请求表，
再考虑何种连接能保留找不到授权行的请求。不要把用户输入拼进 SQL。
复盘：为什么按工单去重后只保留最大的 seen，可能让某个窗口永远漏掉通知？
"""

import sqlite3
from contextlib import closing
from dataclasses import replace

from .answer_signals import READER, Subscription, checked_poll, prepare
from .page_inbox import inbox

HOOK = "poll_subscriptions"


def solve(db: sqlite3.Connection, batch: tuple[Subscription, ...]) -> tuple[tuple[int, str], ...]:
    raise NotImplementedError("TODO LAB-338")


def check():
    a = Subscription(READER, 3, 7, 0)
    b = replace(a, who=replace(READER, viewer="乙"))
    c = replace(a, who=replace(READER, tenant="south'1"))
    missing = replace(a, who=replace(READER, ticket="X"))
    with inbox() as path:
        prepare(path)
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("UPDATE answer_changes SET revision=4 WHERE viewer='甲'")
            db.execute("UPDATE answer_grants SET enabled=0 WHERE viewer='乙'")
            db.execute("INSERT INTO answer_grants VALUES (?, '甲','T7',3,7,1)", (c.who.tenant,))
            db.execute("INSERT INTO answer_changes VALUES (?, '甲','T7',1.5)", (c.who.tenant,))
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN")
            for invalid in ((a,) * 33, (a, replace(b, seen=True)), (replace(a, seen=-1),), (replace(a, seen=1.0),)):
                statements = []
                db.set_trace_callback(statements.append)
                try:
                    solve(db, invalid)
                except ValueError:
                    assert not statements
                else:
                    raise AssertionError("非法批次")
                finally:
                    db.set_trace_callback(None)
            assert checked_poll(db, solve, ()) == ()
            batch = (replace(a, seen=4), b, a, replace(a, seen=5), c, missing, a,
                     replace(a, epoch=2), replace(a, version=8))
            assert checked_poll(db, solve, batch) == (
                (1, "stale"), (2, "changed"), (3, "reset"), (4, "reset"),
                (5, "stale"), (6, "changed"), (7, "stale"), (8, "stale"))
            assert checked_poll(db, solve, (a,) * 32) == tuple((i, "changed") for i in range(32))
