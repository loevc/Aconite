"""LAB-285 用户说“继续”时，怎样跨轮读取同一版报告？

db 处于调用方管理的只读事务，表结构见 page_inbox.inbox。每次调用只取一页。
没有书签时从 published 指定的版本和总页数开始，返回第一页。尚未发布返回 None。
有书签时按其 revision、total 和 next_page 读取，即便新版已经发布。目标页缺失
返回 None，不能用新版或其他交付的正文替代。返回 Reading，末页 bookmark 为 None，
其余页携带同一交付、同一版本和总页数的下一页 Bookmark。重复读取不消费书签。

书签由运行时保存，用户身份和访问权限已核验。交付编号与请求不符，或版本、总页数、
页码不是正整数（排除 bool），或页码超过总页数时抛 ValueError。使用参数化 SQL。
不得修改数据、结束事务或关闭连接。

提示：类比 Go 服务的分页游标，区分哪一次需要读当前发布指针，哪一次已有固定版本。
复盘：为什么不能让数据库读事务一直跨越用户思考的几分钟？
"""

import sqlite3
from contextlib import closing
from dataclasses import replace

from .page_inbox import Bookmark, Reading, inbox

HOOK = "read_report"


def solve(db: sqlite3.Connection, delivery: str, bookmark: Bookmark | None) -> Reading | None:
    raise NotImplementedError("TODO LAB-285")


def check():
    with inbox() as path, closing(sqlite3.connect(path)) as db:
        with db:
            db.executemany("INSERT INTO pages VALUES (?, ?, ?, ?)", (
                ("x", 2, 1, "甲"), ("x", 2, 2, "乙"), ("x", 2, 3, "丙"),
                ("x", 3, 1, "新"), ("y", 2, 4, "其他交付")))
            db.execute("INSERT INTO published VALUES ('x', 3, 1)")
            db.execute("INSERT INTO pages VALUES ('z', 7, 1, '首页'), ('z', 7, 2, '末页')")
            db.execute("INSERT INTO published VALUES ('z', 7, 2)")
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        assert solve(db, "d7", None) is None
        assert solve(db, "z", None) == Reading(7, 1, "首页", Bookmark("z", 7, 2, 2))
        assert solve(db, "x", None) == Reading(3, 1, "新", None)
        saved = Bookmark("x", 2, 3, 2)
        last = replace(saved, next_page=3)
        for _ in range(2):
            assert solve(db, "x", saved) == Reading(2, 2, "乙", last)
        assert solve(db, "x", last) == Reading(2, 3, "丙", None)
        assert solve(db, "x", Bookmark("x", 2, 4, 4)) is None
        for bad in (replace(saved, delivery="y"), replace(saved, next_page=4), replace(saved, next_page=0),
                    replace(saved, revision=True), replace(saved, total=3.0), replace(saved, next_page=True)):
            try:
                solve(db, "x", bad)
            except ValueError:
                continue
            raise AssertionError("必须拒绝跨交付或格式错误的书签")
        assert db.in_transaction
