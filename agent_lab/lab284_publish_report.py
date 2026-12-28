"""LAB-284 新版只到了一半，怎样让读者继续看到完整旧版？

表结构见 page_inbox.inbox。调用者已开启 BEGIN IMMEDIATE。delivery、revision 和正整数
total 来自可信发布请求。published 每个交付至多一行，记录可见版本和总页数。
按以下优先级判断，只处理指定交付。

1. 已发布更高版本返回 stale。同版且总数相同返回 duplicate，同版总数不同返回 conflict。
2. 首次或升级发布，检查目标交付、目标版本的 pages。出现 1..total 之外的页码返回
   conflict，优先于缺页。仅缺页返回 pending。即使正常接收保证连续，也要防范异常导入。
3. 全部齐备才插入或更新 published 并返回 published。其他状态不得写入。

只用参数化 SQL，不改 pages，不管理事务或连接。数据库错误原样传播。
提示：类似 Java 配置中心切换生效版本。复习主键唯一性对 COUNT、MIN、MAX 判断的影响。
复盘：读者分两次查询指针和正文时，如果旧页已被清理，可能读到什么？
"""

import sqlite3
from contextlib import closing

from .page_inbox import inbox, publish_once, visible_pages

HOOK = "publish_report"


def solve(db: sqlite3.Connection, delivery: str, revision: int, total: int) -> str:
    raise NotImplementedError("TODO LAB-284")


def check():
    with inbox() as path, closing(sqlite3.connect(path)) as db:
        assert publish_once(path, solve, 4, 2) == "pending"
        assert visible_pages(db, "d7") == ()
        assert publish_once(path, solve, 4, 1) == "published"
        old = visible_pages(db, "d7")
        assert publish_once(path, solve, 4, 1) == "duplicate"
        assert publish_once(path, solve, 4, 2) == "conflict"
        assert publish_once(path, solve, 3, 1) == "stale"
        assert publish_once(path, solve, 5, 2) == "pending"
        with db:
            db.executemany("INSERT INTO pages VALUES (?, ?, ?, ?)",
                           (("d7", 5, 2, "乙"), ("d8", 5, 1, "他人"), ("d7", 6, 1, "六")))
        assert publish_once(path, solve, 5, 2) == "pending"
        assert publish_once(path, solve, 5, 1) == "conflict"
        assert visible_pages(db, "d7") == old
        with db:
            db.execute("INSERT INTO pages VALUES ('d7', 5, 1, '甲')")
        assert publish_once(path, solve, 5, 2) == "published"
        assert visible_pages(db, "d7") == ((5, 1, "甲"), (5, 2, "乙"))
        db.execute("BEGIN IMMEDIATE")
        assert solve(db, "d8", 5, 1) == "published"
        assert visible_pages(db, "d8") == ((5, 1, "他人"),)
        db.rollback()
        assert visible_pages(db, "d8") == ()
