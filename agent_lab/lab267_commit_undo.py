"""LAB-267 撤销预览通过后，怎样避免只写入半批偏好？

你在 Runtime 内实现事务。db 只存一个会话，无活动事务，表结构见 session_store。
edits 是已验证且无重复字段的非空操作，expected 提供预览时各目标版本。
revision 是运行时分配的新会话版本，大于库中所有版本。输入均合法。

按顺序对每行做条件更新，写入 action、value 和同一个 revision。inherit 也要保留行。
缺行或版本不符时整批回滚，返回 False。全部成功才提交并返回 True。
数据库错误必须回滚并原样抛出。保留其他字段，不关闭连接，不修改输入。

提示：类比 JDBC 的 executeUpdate，思考如何让版本判断与写入在同一条语句内完成。
复盘：在 Python 的 with db 块里直接 return False，退出时会发生什么？
"""

import sqlite3
from contextlib import closing

from .preferences import Edit, session_store, stored

HOOK = "commit_undo"


def solve(db: sqlite3.Connection, edits: tuple[Edit, ...], expected: dict[str, int], revision: int) -> bool:
    raise NotImplementedError("TODO LAB-267")


def check():
    edits = (Edit("language", "inherit"), Edit("style", "set", "列表"))
    expected = {"language": 1, "style": 1}
    with closing(session_store()) as db:
        start = stored(db)
        assert solve(db, edits, {**expected, "style": 0}, 2) is False
        assert not db.in_transaction and stored(db) == start
        assert solve(db, edits, expected, 4) is True
        assert not db.in_transaction
        assert stored(db) == (("language", "inherit", None, 4), ("style", "set", "列表", 4))
        assert solve(db, (Edit("style", "reset"),), {"style": 4}, 5) is True
        assert stored(db) == (("language", "inherit", None, 4), ("style", "reset", None, 5))
        assert not db.in_transaction and expected == {"language": 1, "style": 1}
    with closing(session_store()) as db:
        db.execute("DELETE FROM preference WHERE slot='style'")
        db.commit()
        before = stored(db)
        assert solve(db, edits, expected, 2) is False
        assert not db.in_transaction and stored(db) == before
    with closing(session_store()) as db:
        db.execute("""CREATE TRIGGER fault BEFORE UPDATE ON preference WHEN NEW.slot='style'
                      BEGIN SELECT RAISE(ABORT, '模拟写入失败'); END""")
        try:
            solve(db, edits, expected, 2)
        except sqlite3.IntegrityError as error:
            assert str(error) == "模拟写入失败"
        else:
            raise AssertionError("数据库错误必须传播")
        assert not db.in_transaction and stored(db) == start
