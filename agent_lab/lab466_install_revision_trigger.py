"""LAB-466 两个消费者都能写入处理记录，怎样避免计数与进度分离？

在 revision_sink 的 SQLite 连接上安装一个持久的 AFTER INSERT 触发器，
监听 applied_rows(revision, pos, version)。调用方只用普通 INSERT 追加，
行号 pos 从 0 开始。每一行表示一次凭证复核，版本相同也要分别计数。
本题只处理行，末块完成标记由调用方另行写入。

每插入一行，revision_progress 中必须已有对应修订，sealed 为 0 且
next_pos 等于新行的 pos。否则用 RAISE(ABORT, ...) 拒绝整条语句，
撤销同一语句先前各行的效果，保留外层事务中更早的语句。
合法时仅将该修订的 next_pos 加一，并将跨修订共享的
review_counts(version, hits) 对应次数加一，首次出现时建立计数 1。

solve 返回 None。调用方已开启事务，只执行一条 CREATE TRIGGER，
不提交、不回滚、不关闭连接。不要用 executescript，它可能提交外层事务。
无需完成 LAB-465。表结构见 context_checkpoint.revision_sink。

提示　类比 Java 后端在同一事务内写流水和更新汇总。观察 NEW 中的
字段，想想缺少进度行时 SQL 的 NULL 会怎样影响判断。比较按主键
更新计数与先查后写。复盘　如果调用方改用 executemany，失败时
前面成功的行会和多值 INSERT 一样被撤销吗？
"""

import sqlite3
from contextlib import closing

from .context_checkpoint import revision_sink

HOOK = "install_revision_trigger"


def solve(db: sqlite3.Connection) -> None:
    raise NotImplementedError("TODO LAB-466")


def check():
    with closing(revision_sink()) as db:
        db.execute("BEGIN")
        db.execute("INSERT INTO revision_progress VALUES (6,0,0),(7,0,0),(8,0,1)")
        assert solve(db) is None and db.in_transaction
        assert db.execute("SELECT count(*) FROM sqlite_schema WHERE type='trigger'").fetchone() == (1,)
        db.execute("INSERT INTO applied_rows VALUES (6,0,9),(7,0,9),(6,1,8)")
        for values in ("(6,2,8),(6,4,7)", "(8,0,7)", "(9,0,5)", "(6,1,3)"):
            try:
                db.execute("INSERT INTO applied_rows VALUES " + values)
            except sqlite3.IntegrityError:
                assert db.in_transaction
            else:
                raise AssertionError("拒绝跳号、封存、未知修订和重复位置")
            assert db.execute("SELECT * FROM revision_progress ORDER BY revision").fetchall() == [
                (6, 2, 0), (7, 1, 0), (8, 0, 1)]
            assert db.execute("SELECT * FROM review_counts ORDER BY version").fetchall() == [(8, 1), (9, 2)]
            assert db.execute("SELECT count(*) FROM applied_rows").fetchone() == (3,)
        db.execute("INSERT INTO applied_rows VALUES (6,2,9)")
        assert db.execute("SELECT hits FROM review_counts WHERE version=9").fetchone() == (3,)
        db.rollback()
        assert not db.execute("SELECT * FROM revision_progress").fetchall()
        assert not db.execute("SELECT * FROM sqlite_schema WHERE type='trigger'").fetchall()
