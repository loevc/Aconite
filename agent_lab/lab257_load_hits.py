"""LAB-257 一次查询取齐一页候选摘要的来源。

参见 memory_index.SCHEMA。keys 是排序服务给出的至多 64 个文档编号，可重复。
仅返回 owner 在 docs 中存在的文档，按 keys 首次出现顺序去重。每份构造一个 Hit，
refs 包含该文档全部来源，按 slot 升序组装成 Change 元组。无来源的文档也要返回，
其 refs 为空。不要提前用 heads 过滤。编号仅在同租户、同用户下唯一。
空输入直接返回空元组。否则只执行一条参数化只读查询。不得改变连接或事务状态。

提示：像 MyBatis 批量查询后恢复推荐顺序，SQL 的 IN 条件不保证返回顺序。
复盘：同名文档在另一个租户也存在，仅对 docs 加过滤是否足够？
"""

from dataclasses import replace
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from .memory_forget import LANG, LANGUAGE, LIN, MIXED, OTHER, STYLE, TABLE, Hit, Owner
from .memory_index import connect, seed

HOOK = "load_hits"


def solve(db: sqlite3.Connection, owner: Owner, keys: tuple[str, ...]) -> tuple[Hit, ...]:
    raise NotImplementedError("TODO LAB-257")


def check():
    with TemporaryDirectory() as folder:
        path = Path(folder) / "lab.db"
        seed(path)
        with connect(path) as db:
            db.execute("INSERT INTO docs VALUES ('ops','lin',?)", ("lin's",))
            db.execute("INSERT INTO docs VALUES ('ops','yan','table')")
            db.execute("INSERT INTO refs VALUES ('ops','yan','table','theme',7,'m7')")
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN")
            statements = []
            db.set_trace_callback(statements.append)
            assert solve(db, LIN, ()) == () and not statements
            keys = ("table", "missing", "lin's", "table", "summary-v1", "lang")
            assert solve(db, LIN, keys) == (
                TABLE, Hit("lin's", LIN, ()), replace(MIXED, refs=(LANG, STYLE)), LANGUAGE)
            assert len(statements) == 1 and db.in_transaction
            db.set_trace_callback(None)
            assert solve(db, OTHER.owner, keys) == (Hit("table", OTHER.owner, (OTHER,)),)
            assert solve(db, LIN, ("unknown",)) == ()
