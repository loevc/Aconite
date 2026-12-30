"""LAB-492 一次诊断要读多个归并块，只有部分块还在怎么办？

db 已在调用方的 SQLite 事务中。receipt_block(block_id, generation)
按编号保存当前代次，receipt_pin(block_id, generation, owner) 以三列
为联合主键，可能有旧代登记。owner 是非空字符串，blocks 按读取顺序
给出 (编号, 代次)，可能重复。无需完成 LAB-491。

只要有一项缺失或换代，整批返回 None，已有登记不能代替当前块。
全部有效时，为 owner 补齐登记，按首次请求顺序返回本次新增的块元组。
重复请求、同一读者已有的登记均不重复写。空批和整批重试返回 ()。
其他读者可共享同一块。不要修改块表或已有登记。

使用参数绑定。失败时撤销本次新增，数据库异常清理后原样传播。
保留调用方之前的写入和事务边界，不要提交、整体回滚或关闭连接。

提示　类比 JDBC 的 Savepoint，注意回到保存点和释放保存点的区别。
复盘　若调用方只想释放本次取得的引用，为何要区分 None、() 和非空结果？
"""

import sqlite3
from contextlib import closing

from .context_checkpoint import receipt_block_store

HOOK = "pin_receipt_batch"
Block = tuple[int, int]


def solve(db: sqlite3.Connection, owner: str, blocks: tuple[Block, ...]
          ) -> tuple[Block, ...] | None:
    raise NotImplementedError("TODO LAB-492")


def check():
    with closing(receipt_block_store()) as db:
        db.execute("INSERT INTO receipt_pin VALUES (6, 3, 'outer')")
        query = "SELECT * FROM receipt_pin ORDER BY block_id, generation, owner"
        before = db.execute(query).fetchall()
        assert solve(db, "C", ()) == ()
        for batch in (((4, 2), (8, 2)), ((8, 3), (9, 1)), ((4, 2), (4, 1))):
            assert solve(db, "C", batch) is None
            assert db.in_transaction and db.execute(query).fetchall() == before
        db.execute("""CREATE TEMP TRIGGER deny_pin BEFORE INSERT ON receipt_pin
                      WHEN NEW.block_id = 4 BEGIN SELECT RAISE(ABORT, 'pin denied'); END""")
        batch = ((8, 3), (6, 3), (8, 3), (4, 2))
        try:
            solve(db, "A", batch)
        except sqlite3.IntegrityError as exc:
            assert str(exc) == "pin denied"
        else:
            raise AssertionError("写入失败应传播")
        assert db.in_transaction and db.execute(query).fetchall() == before
        db.execute("DROP TRIGGER deny_pin")
        assert solve(db, "A", batch) == ((8, 3), (4, 2))
        changes = db.total_changes
        assert solve(db, "A", batch) == () and db.total_changes == changes
        assert solve(db, "O'Neil", ((8, 3),)) == ((8, 3),)
        assert db.execute(query).fetchall() == sorted(before + [
            (8, 3, "A"), (4, 2, "A"), (8, 3, "O'Neil")])
        db.rollback()
        assert db.execute("SELECT count(*) FROM receipt_pin").fetchone() == (3,)
