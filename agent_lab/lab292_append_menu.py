"""LAB-292 两个执行者争用最后一次作答机会，如何避免覆盖已提交的选择？

调用方已开启 BEGIN IMMEDIATE。menu_log 结构见 page_inbox.create_menu_log。
日志合法且从 1 连续编号。expected 是计算本次动作时看到的已提交条数，status 是
该动作产生的合法新状态。输入合法。只处理 reply.menu_id 对应的菜单，按顺序判断：

1. 消息编号已存在，原文和状态都相同返回 replay，否则返回 conflict。即使菜单已关闭、
   expected 已过时也优先核对消息身份。不要对原文做清洗。
2. 新消息的 expected 与当前条数不同返回 stale。相同但最后一条状态不是 open 返回 closed。
3. 空菜单或开放菜单可追加一行，序号为 expected + 1，返回 appended。

只有 appended 可以写入。使用参数化 SQL，不能提交、回滚或关闭连接，异常原样传播。
提示：类比 Java 事件存储，消息编号回答“是否做过”，预期版本回答“还能否按旧状态做”。
复盘：为什么写锁已经串行化了事务，仍然需要检查事务开始前读取的版本？
"""

import sqlite3
from contextlib import closing

from .page_inbox import MenuReply, PICK_TWO, append_once, inbox, race_menu, seed_menu_log

HOOK = "append_menu"


def solve(db: sqlite3.Connection, reply: MenuReply, expected: int, status: str) -> str:
    raise NotImplementedError("TODO LAB-292")


def check():
    with inbox() as path:
        seed_menu_log(path, "inbox-restore-open")
        other = MenuReply("x'y", "b", "a'b")
        assert append_once(path, solve, other, "open", 0) == "appended"
        assert append_once(path, solve, PICK_TWO, "selected", 0) == "stale"
        assert append_once(path, solve, PICK_TWO, "selected", 3) == "stale"
        assert append_once(path, solve, PICK_TWO, "selected") == "appended"
        assert append_once(path, solve, PICK_TWO, "selected") == "replay"
        assert append_once(path, solve, PICK_TWO, "cancelled") == "conflict"
        changed = MenuReply("m4", "b", PICK_TWO.text + " ")
        assert append_once(path, solve, changed, "selected") == "conflict"
        late = MenuReply("m4", "c", "取消")
        assert append_once(path, solve, late, "cancelled") == "stale"
        assert append_once(path, solve, late, "cancelled", 2) == "closed"
        with closing(sqlite3.connect(path)) as db:
            db.execute("BEGIN IMMEDIATE")
            assert solve(db, MenuReply("fresh", "1", "取消"), 0, "cancelled") == "appended"
            db.rollback()
            assert db.execute("SELECT 1 FROM menu_log WHERE menu_id='fresh'").fetchone() is None
    with inbox() as path:
        seed_menu_log(path, "inbox-restore-open")
        assert sorted(race_menu(path, solve)) == ["appended", "stale"]
