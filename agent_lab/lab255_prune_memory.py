"""LAB-255 一条偏好失效后，哪些索引文档也要清掉？

参见 memory_index.SCHEMA。调用方已开启写事务和外键约束。只检查 owner 名下的 docs。
一个文档至少有一条 refs，且每条都须在同租户、用户的 heads 中找到同 slot、同版本、
同来源的有效行。空来源无效。任一条件不满足就删除整份文档（含混合摘要），依赖行
由外键级联删除。返回删除文档数，不计 refs 行。保留 heads 和其他用户的记录。
仅用一条参数化 DELETE 完成，不提交、不回滚、不关闭连接。不得依赖事件到达顺序。

提示：像 SQL 反连接，分别考虑完全没有来源和有一条来源匹配失败的情况。
复盘：为什么只删除失效的 refs 行可能让混合摘要继续命中？
"""

from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from .memory_forget import LIN, OTHER, Owner
from .memory_index import connect, documents, read_heads, seed

HOOK = "prune_memory"


def solve(db: sqlite3.Connection, owner: Owner) -> int:
    raise NotImplementedError("TODO LAB-255")


def check():
    with TemporaryDirectory() as folder:
        path = Path(folder) / "lab.db"
        seed(path)
        with connect(path) as db:
            db.execute("BEGIN IMMEDIATE")
            assert solve(db, LIN) == 0
            db.execute("INSERT INTO docs VALUES ('ops','lin','empty')")
            for doc, slot, version, source in (("wrong", "language", 1, "bad"),
                                                ("missing", "unknown", 1, "x"), ("old", "language", 2, "m2")):
                db.execute("INSERT INTO docs VALUES ('ops','lin',?)", (doc,))
                db.execute("INSERT INTO refs VALUES ('ops','lin',?,?,?,?)", (doc, slot, version, source))
            db.execute("UPDATE heads SET source=NULL WHERE tenant='ops' AND slot='style'")
            heads = read_heads(db)
            statements = []
            db.set_trace_callback(statements.append)
            assert solve(db, LIN) == 6
            db.set_trace_callback(None)
            # SQLite 外键级联可能多次报告同一条父语句。
            assert len(set(statements)) == 1 and "DELETE" in statements[0].upper()
            assert documents(db) == ("lang",) and documents(db, OTHER.owner) == ("table",)
            assert db.execute("SELECT count(*) FROM refs").fetchone() == (2,)
            assert solve(db, LIN) == 0 and read_heads(db) == heads and db.in_transaction
            db.rollback()
            assert documents(db) == ("lang", "summary-v1", "table")
