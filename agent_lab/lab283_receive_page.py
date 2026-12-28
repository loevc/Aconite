"""LAB-283 两个执行者同时补发同一页，收件箱怎样保证顺序和幂等？

运行时用独立 SQLite 连接，进入本函数前已经开启 BEGIN IMMEDIATE。表结构见
page_inbox.inbox。每个 (delivery, revision) 的已收页码从 1 开始连续，无缺口。
key 各字段合法。若该页已存在，正文完全一致返回 duplicate，否则返回 conflict。
若尚未收到该页，仅允许插入本组的下一页并返回 accepted，跳号返回 gap。
首次接收之外不得改写数据。使用参数化 SQL，不提交、回滚或关闭连接，异常原样传播。

提示：类比 Java 事务中的幂等消费。先区分唯一键约束能保证什么，再考虑它能否阻止跳号。
复盘：为什么只在发送端查询一次“未送达”，仍然可能有两个执行者进入续发？
"""

import sqlite3
from contextlib import closing

from .localized_report import LOST_KEY, SAMPLE_MESSAGES, PageKey
from .page_inbox import attempt, inbox, race, rows

HOOK = "receive_page"


def solve(db: sqlite3.Connection, key: PageKey, body: str) -> str:
    raise NotImplementedError("TODO LAB-283")


def check():
    with inbox() as path:
        assert attempt(path, solve, PageKey("d7", 4, 3), "三") == "gap"
        assert attempt(path, solve, PageKey("d7", 5, 2), "二") == "gap"
        assert attempt(path, solve, PageKey("d8", 4, 1), "A's page") == "accepted"
        assert attempt(path, solve, PageKey("d7", 5, 1), "新版") == "accepted"
        assert sorted(race(path, solve, ("二", "二"))) == ["accepted", "duplicate"]
        assert attempt(path, solve, PageKey("d7", 4, 3), "三") == "accepted"
        assert attempt(path, solve, LOST_KEY, "二") == "duplicate"
        assert attempt(path, solve, LOST_KEY, "二 ") == "conflict"
        with closing(sqlite3.connect(path)) as db:
            before = rows(db)
            db.execute("BEGIN IMMEDIATE")
            assert solve(db, PageKey("d7", 4, 4), "四") == "accepted"
            db.rollback()
            assert rows(db) == before
    with inbox() as path:
        bodies = (SAMPLE_MESSAGES[1], "不同的正文")
        results = race(path, solve, bodies)
        assert sorted(results) == ["accepted", "conflict"]
        with closing(sqlite3.connect(path)) as db:
            assert rows(db)[-1] == ("d7", 4, 2, bodies[results.index("accepted")])
