"""LAB-491 扫描结束后读者才登记，如何把最后一次检查放进删除操作？

实现 LAB-490 的 remove_if_idle 存储回调。db 是调用方已开启事务的
SQLite 连接。receipt_block(block_id, generation) 以编号为主键，
每个编号只有一个当前代次。receipt_pin(block_id, generation, owner)
记录持有者，可能保留旧代登记。任意一个同编号同代的持有者都能阻止删除。

只执行一条参数化 DELETE，同时核对编号、代次以及引用。仅当目标仍是
当前代且无人持有时删除该行并返回 True。已消失、换代或被占用都返回
False。不要修改登记、提交、回滚或关闭连接。数据库异常原样传播。
无需完成 LAB-490。

提示　类比 Go 的 ExecContext 和 RowsAffected。思考子查询应该与
外层行的哪些列关联，以及连接累计变更数能否代表这次操作。
复盘　若读者登记时也能引用已经消失的块，读者侧还缺哪项约束？
"""

import sqlite3
from contextlib import closing

from .context_checkpoint import receipt_block_store

HOOK = "remove_idle_receipt"


def solve(db: sqlite3.Connection, block_id: int, generation: int) -> bool:
    raise NotImplementedError("TODO LAB-491")


def check():
    with closing(receipt_block_store()) as db:
        log = []
        db.set_trace_callback(log.append)
        for key, gen, expected in ((4, 1, False), (6, 3, False), (9, 3, False),
                                   (8, 3, True), (8, 3, False), (4, 2, True)):
            log.clear()
            assert solve(db, key, gen) is expected
            assert len(log) == 1 and log[0].lstrip().upper().startswith("DELETE")
            assert db.in_transaction
        assert db.execute("SELECT * FROM receipt_block").fetchall() == [(6, 3)]
        assert db.execute("SELECT count(*) FROM receipt_pin").fetchone() == (3,)
        db.rollback()
        assert db.execute("SELECT count(*) FROM receipt_block").fetchone() == (3,)
        db.execute("BEGIN")
        db.execute("DROP TABLE receipt_pin")
        try:
            solve(db, 8, 3)
        except sqlite3.OperationalError:
            assert db.in_transaction
        else:
            raise AssertionError("登记表不可用时应传播数据库异常")
