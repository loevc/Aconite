"""LAB-254 把异步到达的记忆变更投影到 SQLite。

见 memory_index.SCHEMA 的 heads 表。调用方已开启写事务，change 已验证。
按 tenant、user、slot 定位当前行。不存在或版本更高时保存新版本和来源并返回
"applied"。遗忘也要保存一行，source 为 SQL NULL。低版本返回 "stale"。
相同版本、相同来源（含两个 NULL）返回 "duplicate"。相同版本不同来源抛 ValueError。
除 applied 外不修改任何数据。本投影只保留最新版本，历史冲突由上游 251 检查。
使用参数化 SQL，不提交、不回滚、不关闭连接。

提示：类比 Spring 事务内的 DAO。SQL 中比较两个 NULL 与 Python 比较两个 None 有何不同？
复盘：先收到遗忘再收到第一条记录，为什么不能把遗忘当成一次普通 DELETE？
"""

from dataclasses import replace
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from .memory_forget import AGAIN, FORGET, LIN, OTHER, STYLE, Change, Owner
from .memory_index import connect, read_heads, seed

HOOK = "advance_index"


def solve(db: sqlite3.Connection, change: Change) -> str:
    raise NotImplementedError("TODO LAB-254")


def check():
    with TemporaryDirectory() as folder:
        path = Path(folder) / "lab.db"
        seed(path)
        with connect(path) as db:
            before = read_heads(db)
            db.execute("BEGIN IMMEDIATE")
            assert solve(db, FORGET) == "applied"
            assert solve(db, FORGET) == "duplicate"
            assert solve(db, STYLE) == "stale"
            assert read_heads(db) == (before[0], ("style", 2, None))
            try:
                solve(db, replace(FORGET, source="other"))
            except ValueError:
                assert read_heads(db)[1] == ("style", 2, None)
            else:
                raise AssertionError("同版不同来源不能覆盖")
            assert solve(db, AGAIN) == "applied"
            assert solve(db, AGAIN) == "duplicate"
            assert solve(db, FORGET) == "stale"
            owner = Owner(LIN.tenant, "li'n")
            assert solve(db, replace(FORGET, owner=owner)) == "applied"
            assert read_heads(db, owner) == (("style", 2, None),)
            assert read_heads(db)[1] == ("style", 3, "m3")
            assert read_heads(db, OTHER.owner) == (("style", 9, "outside"),)
            assert db.in_transaction
            db.rollback()
            assert read_heads(db) == before and read_heads(db, owner) == ()
