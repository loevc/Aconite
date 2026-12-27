"""LAB-256 后台摘要生成完毕，能写回索引吗？

见 memory_index.SCHEMA。运行器已经开启写事务。owner 是可信身份，hit 是后台产物。
先校验 hit.owner 与各来源的 owner 均匹配、refs 非空且 slot 唯一。非法抛 ValueError。
再核对每条来源和当前 heads 的 slot、version、source。若任一缺失、来源为 None
或版本、来源不符，返回 "obsolete"，不写入。最后处理同一用户下的文档编号：
不存在则用参数化 SQL 写入 docs 和全部 refs，返回 "installed"。已存在且来源集合
完全相同（顺序不计）返回 "duplicate"。同编号不同来源抛 ValueError，不得覆盖。
校验失败时不产生部分写入。数据库异常原样上抛，由调用方回滚。不要自行结束事务。

提示：像 Java 异步任务完成后再读一次最新版本。后台生成期间不要持有数据库写锁。
复盘：为什么在任务启动时检查一次权限和版本仍可能让旧摘要重新出现？
"""

from dataclasses import replace
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from .memory_forget import FORGET, FRESH, LANG, LIN, MIXED, OTHER, STYLE, Hit, Owner
from .memory_index import connect, documents, seed

HOOK = "install_summary"


def solve(db: sqlite3.Connection, owner: Owner, hit: Hit) -> str:
    raise NotImplementedError("TODO LAB-256")


def check():
    with TemporaryDirectory() as folder:
        path = Path(folder) / "lab.db"
        seed(path)
        with connect(path) as db:
            db.execute("BEGIN IMMEDIATE")
            before = documents(db)
            assert solve(db, LIN, FRESH) == "obsolete"
            assert solve(db, LIN, Hit("gone", LIN, (LANG, FORGET))) == "obsolete"
            assert solve(db, LIN, Hit("missing", LIN, (replace(LANG, slot="theme"),))) == "obsolete"
            assert solve(db, LIN, Hit("wrong", LIN, (replace(LANG, source="other"),))) == "obsolete"
            assert solve(db, LIN, replace(MIXED, refs=(LANG, STYLE))) == "duplicate"
            for hit in (replace(MIXED, owner=OTHER.owner), Hit("bad", LIN, (LANG, OTHER)),
                        Hit("empty", LIN, ()), Hit("dup", LIN, (LANG, LANG)), Hit("lang", LIN, (STYLE,))):
                try:
                    solve(db, LIN, hit)
                except ValueError:
                    continue
                raise AssertionError("非法或冲突任务必须拒绝")
            assert documents(db) == before
            assert db.execute("SELECT slot FROM refs WHERE doc='lang'").fetchall() == [("language",)]
            new = replace(MIXED, key="lin's summary")
            assert solve(db, LIN, new) == "installed"
            assert solve(db, LIN, new) == "duplicate"
            assert db.execute("SELECT slot,version,source FROM refs WHERE tenant=? AND user=? AND doc=? ORDER BY slot",
                              (LIN.tenant, LIN.user, new.key)).fetchall() == [("language", 1, "m2"), ("style", 1, "m1")]
            assert db.in_transaction
            db.rollback()
            assert documents(db) == before
