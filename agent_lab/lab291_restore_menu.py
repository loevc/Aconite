"""LAB-291 进程重启后，如何恢复菜单状态且不重复解析历史回复？

调用方已开启只读事务。menu_log 结构见 page_inbox.create_menu_log。menu_id 唯一标识
一份菜单，budget 是原始作答次数。日志只记录已消耗机会的消息，status 是当时处理
完该条后的状态。只查目标菜单，按 seq 从 1 开始的连续顺序恢复 MenuState，保留
MenuReply 的编号与原文。无记录返回初始状态。使用参数化 SQL，不结束事务。

预算须为正整数，排除 bool。每条扣一次。open 要求还有机会，exhausted 要求刚好用完。
selected、cancelled 可发生在任一次有效作答后。这三个终态之后不能再有记录。
预算无效、序号非整数或不连续、消息编号重复、状态未知或违反上述约束均抛 ValueError。
其余字段合法。不得调用解析器或重新执行历史动作。

提示：像 Java 服务从事件日志恢复聚合状态，区分提交顺序、消息编号与插入顺序。
复盘：如果升级了中文解析器，用新规则重新解释旧回复可能造成什么问题？
"""

import sqlite3
from contextlib import closing

from .page_inbox import MenuReply, MenuState, create_menu_log

HOOK = "restore_menu"


def solve(db: sqlite3.Connection, menu_id: str, budget: int) -> MenuState:
    raise NotImplementedError("TODO LAB-291")


def check():
    with closing(sqlite3.connect(":memory:")) as db:
        create_menu_log(db)
        key = "user's-menu"
        db.executemany("INSERT INTO menu_log VALUES (?, ?, ?, ?, ?)", (
            (key, 2, "a", "旧表达", "selected"), (key, 1, "z", "不确定", "open"),
            ("other", 1, "z", "取消", "cancelled"), ("last", 1, "m", "未知", "exhausted"),
            ("waiting", 1, "a", "再说", "open"),
        ))
        bad = (((2, "a", "open"),), ((1, "a", "open"), (2, "a", "selected")),
               ((1, "a", "cancelled"), (2, "b", "selected")), ((1, "a", "exhausted"),),
               ((1, "a", "open"), (2, "b", "open")), ((1, "a", "unknown"),))
        for i, batch in enumerate(bad):
            db.executemany("INSERT INTO menu_log VALUES (?, ?, ?, '原文', ?)",
                           ((str(i), *row) for row in batch))
        db.commit()
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        assert solve(db, "empty", 3) == MenuState(3)
        assert solve(db, "waiting", 2) == MenuState(1, (MenuReply("waiting", "a", "再说"),))
        seen = (MenuReply(key, "z", "不确定"), MenuReply(key, "a", "旧表达"))
        assert solve(db, key, 3) == MenuState(1, seen, "selected")
        assert solve(db, "other", 1) == MenuState(0, (MenuReply("other", "z", "取消"),), "cancelled")
        assert solve(db, "last", 1) == MenuState(0, (MenuReply("last", "m", "未知"),), "exhausted")
        for menu, budget in [("empty", 0), ("empty", True), ("empty", 2.5), (key, 1),
                             *((str(i), 2) for i in range(len(bad)))]:
            try:
                solve(db, menu, budget)
            except ValueError:
                continue
            raise AssertionError("损坏的日志或预算必须拒绝")
        assert db.in_transaction
