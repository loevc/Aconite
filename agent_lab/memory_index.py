"""在独立的临时 SQLite 文件中模拟偏好索引的异步维护。"""

from contextlib import closing
from dataclasses import replace
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from .memory_forget import AGAIN, FORGET, LANG, LIN, OTHER, STYLE
from .runtime import Policies


SCHEMA = """
CREATE TABLE heads (
    tenant TEXT NOT NULL, user TEXT NOT NULL, slot TEXT NOT NULL,
    version INTEGER NOT NULL, source TEXT,
    PRIMARY KEY (tenant, user, slot)
);
"""

STREAMS = {
    "index-lag": (FORGET, STYLE),
    "index-restore": (AGAIN, FORGET, STYLE),
    "index-repeat": (FORGET, FORGET),
    "index-foreign": (OTHER, LANG),
    "index-clash": (FORGET, replace(FORGET, source="m9")),
}
CASES = {name: (254,) for name in STREAMS}
CASES["index-demo"] = ()


def connect(path):
    db = sqlite3.connect(path, isolation_level=None)
    db.execute("PRAGMA foreign_keys = ON")
    return closing(db)


def seed(path):
    with connect(path) as db:
        db.executescript(SCHEMA)
        db.executemany("INSERT INTO heads VALUES (?,?,?,?,?)", [
            (c.owner.tenant, c.owner.user, c.slot, c.version, c.source) for c in (STYLE, LANG, OTHER)
        ])


def read_heads(db, owner=LIN):
    return tuple(db.execute("SELECT slot,version,source FROM heads WHERE tenant=? AND user=? ORDER BY slot",
                            (owner.tenant, owner.user)))


def advance(policy, db, change):
    if policy.advance_index is None:
        raise ValueError("需要 LAB-254")
    with db:
        db.execute("BEGIN IMMEDIATE")
        return policy.advance_index(db, change)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    with TemporaryDirectory() as folder:
        path = Path(folder) / "index.db"
        seed(path)
        with connect(path) as db:
            if case == "index-demo":
                return (f"ops/lin {read_heads(db)}", "待投递 style@3 重新记住、style@2 遗忘、style@1 旧副本")
            lines = [advance(policy, db, c) for c in STREAMS[case]]
        with connect(path) as db:
            return (*lines, f"ops/lin {read_heads(db)}")
