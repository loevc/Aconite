"""LAB-294 菜单已关闭，进程却在读页前退出。如何留下可恢复的续读任务？

上游已从原菜单解析出合法书签。调用方在 db 上开启了 BEGIN IMMEDIATE。
在同一个连接调用一次 append(db, reply, expected, "selected")，语义见 LAB-292。
只有 appended 才在 read_outbox 新增一条待办，字段见 read_outbox.create_outbox。
用回复的菜单和消息编号标识任务，原样冻结书签四个字段，不保存正文或回复原文。
其余结果包括 replay 均不改待办。返回 append 的原结果。

使用参数化 SQL。已有相同主键时必须让插入失败，不覆盖或吞错。所有异常原样传播，
由调用方负责提交或回滚。不要打开新连接、执行读页或发送消息。

提示：类比 Java 事务发件箱，先画出两个写操作和唯一的提交点。
复盘：如果补发成功后删除了待办，为什么收到 replay 时不能再补建一条？
"""

import sqlite3
from collections.abc import Callable
from contextlib import closing
from unittest.mock import Mock

from .page_inbox import Bookmark, MenuReply
from .read_outbox import create_outbox, pending

HOOK = "enqueue_read"


def solve(db: sqlite3.Connection, reply: MenuReply, expected: int, bookmark: Bookmark,
          append: Callable[[sqlite3.Connection, MenuReply, int, str], str]) -> str:
    raise NotImplementedError("TODO LAB-294")


def check():
    reply = MenuReply("m'5", "b", "选第一项")
    mark = Bookmark("r'9", 7, 6, 3)
    with closing(sqlite3.connect(":memory:")) as db:
        create_outbox(db)
        db.execute("INSERT INTO read_outbox VALUES ('m1', 'b', 'd1', 1, 2, 1)")
        db.commit()
        original = pending(db)
        db.execute("BEGIN IMMEDIATE")
        for result in ("stale", "replay", "conflict", "closed"):
            append = Mock(return_value=result)
            assert solve(db, reply, 4, mark, append) == result
            append.assert_called_once_with(db, reply, 4, "selected")
            assert db.in_transaction and pending(db) == original

        failure = sqlite3.OperationalError("日志写入失败")
        try:
            solve(db, reply, 4, mark, Mock(side_effect=failure))
        except sqlite3.OperationalError as exc:
            assert exc is failure and db.in_transaction and pending(db) == original
        else:
            raise AssertionError("日志异常必须原样传播")

        def accepted(conn, message, version, status):
            assert pending(conn) == original, "先确认菜单写入结果"
            return "appended"

        append = Mock(side_effect=accepted)
        assert solve(db, reply, 4, mark, append) == "appended"
        append.assert_called_once_with(db, reply, 4, "selected")
        saved = (("m'5", "b", "r'9", 7, 6, 3), *original)
        assert db.in_transaction and pending(db) == saved
        try:
            solve(db, reply, 4, Bookmark("changed", 8, 1, 1), Mock(return_value="appended"))
        except sqlite3.IntegrityError:
            assert db.in_transaction and pending(db) == saved
        else:
            raise AssertionError("重复主键必须报错")
        db.rollback()
        assert pending(db) == original
