"""LAB-331 同一工单、相同版本，能否复用另一人的回答？

db 是已开启的只读快照。who 由可信会话提供，三个非空字段都区分大小写，
不得拼成分隔符字符串。epoch 是会话持有的授权代次，version 是请求的证据版本。
先验证二者为正整数（排除 bool），否则抛 ValueError。

表结构见 answer_delivery.create_audiences。仅当 answer_grants 中该租户、读者、
工单的 enabled 为 1，代次和版本均与请求相同，且 answer_index 有完全对应的
缓存条目时，调用一次 open_entry(entry)，原样返回其结果（可能为 None）。
其余情况直接返回 None。不能试读其他条目、回退旧版本或在拒绝时说明原因。

以参数化 SQL 在库内限定范围，不遍历整个缓存。不结束事务，不更新权限，
数据库和回调异常原样传播。回调负责校验内容，当前函数负责决定是否允许打开。

提示：类比 Java 中有多个字段的联合主键。哪些条件属于当前授权，哪些属于缓存？
复盘：重新授予同一权限后，为什么仍要区分授权代次与证据版本？
"""

import sqlite3
from collections.abc import Callable
from contextlib import closing
from unittest.mock import Mock

from .answer_delivery import Audience, Verdict, create_audiences

HOOK = "audience_answer"


def solve(db: sqlite3.Connection, who: Audience, epoch: int, version: int,
          open_entry: Callable[[int], Verdict | None]) -> Verdict | None:
    raise NotImplementedError("TODO LAB-331")


def check():
    who = Audience("a:b", "c", "T'7")
    forbidden = Mock(side_effect=AssertionError("禁止试读"))
    with closing(sqlite3.connect(":memory:")) as db:
        create_audiences(db)
        db.executemany("INSERT INTO answer_index VALUES (?,?,?,?,?,?)", [
            (1, "a", "b:c", "T'7", 4, 9), (2, "a:b", "C", "T'7", 4, 9),
            (3, "a:b", "c", "T'8", 4, 9), (4, "a:b", "c", "T'7", 3, 9),
            (5, "a:b", "c", "T'7", 4, 8), (6, "A:B", "c", "T'7", 4, 9)])

        def read(callback=forbidden, epoch=4, version=9):
            db.execute("PRAGMA query_only=ON")
            try:
                result = solve(db, who, epoch, version, callback)
                assert db.in_transaction
                return result
            finally:
                db.execute("PRAGMA query_only=OFF")

        for e, v in ((0, 9), (True, 9), (4, 9.0), (4, -1), (4, False)):
            try:
                read(epoch=e, version=v)
            except ValueError:
                continue
            raise AssertionError("非法代次或版本")
        assert read(epoch=3) is None
        db.execute("INSERT INTO answer_grants VALUES (?,?,?,4,9,1)", ("a:b", "c", "T'7"))
        assert read() is None
        assert read(epoch=3) is None and read(version=8) is None
        db.execute("INSERT INTO answer_index VALUES (87,?,?,?,4,9)", ("a:b", "c", "T'7"))
        for value in (None, ("symptom", (8,))):
            callback = Mock(return_value=value)
            assert read(callback) is value
            callback.assert_called_once_with(87)
        fault = OSError("载入失败")
        try:
            read(Mock(side_effect=fault))
        except OSError as exc:
            assert exc is fault
        else:
            raise AssertionError("打开异常应原样传播")
        db.execute("UPDATE answer_grants SET enabled=0")
        assert read() is None
