"""在独立的临时 SQLite 文件中模拟偏好索引的异步维护。"""

from contextlib import closing
from dataclasses import replace
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from .memory_forget import AGAIN, FORGET, FRESH, LANG, LANGUAGE, LIN, MIXED, OTHER, STYLE, TABLE, Change
from .runtime import Policies


SCHEMA = """
CREATE TABLE heads (
    tenant TEXT NOT NULL, user TEXT NOT NULL, slot TEXT NOT NULL,
    version INTEGER NOT NULL, source TEXT,
    PRIMARY KEY (tenant, user, slot)
);
CREATE TABLE docs (
    tenant TEXT NOT NULL, user TEXT NOT NULL, doc TEXT NOT NULL,
    PRIMARY KEY (tenant, user, doc)
);
CREATE TABLE refs (
    tenant TEXT NOT NULL, user TEXT NOT NULL, doc TEXT NOT NULL,
    slot TEXT NOT NULL, version INTEGER NOT NULL, source TEXT NOT NULL,
    PRIMARY KEY (tenant, user, doc, slot),
    FOREIGN KEY (tenant, user, doc) REFERENCES docs ON DELETE CASCADE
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
PRUNES = {
    "prune-forget": (FORGET,),
    "prune-update": (AGAIN, FORGET),
    "prune-idempotent": (FORGET, FORGET),
    "prune-unchanged": (LANG,),
}
CASES.update({name: (254, 255) for name in PRUNES})
BUILDS = {
    "install-late": (FORGET, MIXED),
    "install-fresh": (AGAIN, FRESH),
    "install-replay": (AGAIN, FRESH, FORGET, FRESH, MIXED),
    "install-early": (FRESH, AGAIN, FRESH),
    "install-clash": (replace(LANGUAGE, refs=(STYLE,)),),
}
CASES.update({name: (254, 255, 256) for name in BUILDS})
CASES["install-demo"] = ()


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
        neighbor = replace(TABLE, owner=OTHER.owner, refs=(OTHER,))
        for hit in (TABLE, MIXED, LANGUAGE, neighbor):
            key = (hit.owner.tenant, hit.owner.user, hit.key)
            db.execute("INSERT INTO docs VALUES (?,?,?)", key)
            db.executemany("INSERT INTO refs VALUES (?,?,?,?,?,?)",
                           [(*key, ref.slot, ref.version, ref.source) for ref in hit.refs])


def documents(db, owner=LIN):
    return tuple(row[0] for row in db.execute(
        "SELECT doc FROM docs WHERE tenant=? AND user=? ORDER BY doc", (owner.tenant, owner.user)))


def read_heads(db, owner=LIN):
    return tuple(db.execute("SELECT slot,version,source FROM heads WHERE tenant=? AND user=? ORDER BY slot",
                            (owner.tenant, owner.user)))


def advance(policy, db, change, *, prune=False):
    if policy.advance_index is None:
        raise ValueError("需要 LAB-254")
    with db:
        db.execute("BEGIN IMMEDIATE")
        status = policy.advance_index(db, change)
        if not prune:
            return status
        if policy.prune_memory is None:
            raise ValueError("需要 LAB-255")
        removed = policy.prune_memory(db, change.owner)
        return f"{status} removed={removed}"


def install(policy, db, hit):
    if policy.install_summary is None:
        raise ValueError("需要 LAB-256")
    with db:
        db.execute("BEGIN IMMEDIATE")
        return policy.install_summary(db, LIN, hit)


def replay(policy, path, events):
    lines = []
    for item in events:
        with connect(path) as db:
            if isinstance(item, Change):
                result = advance(policy, db, item, prune=True)
                lines.append(f"{item.slot}@{item.version} {result}")
            else:
                lines.append(f"{item.key} {install(policy, db, item)}")
    with connect(path) as db:
        return (*lines, f"remaining={documents(db)}")


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "install-demo":
        return ("旧摘要读取 style@1 与 language@1。", "用户遗忘 style@2，又记住 style@3。",
                "新摘要先完成。随后旧遗忘事件再次投递，旧摘要最后才完成。")
    with TemporaryDirectory() as folder:
        path = Path(folder) / "index.db"
        seed(path)
        if case in BUILDS:
            return replay(policy, path, BUILDS[case])
        if case in PRUNES:
            with connect(path) as db:
                lines = [advance(policy, db, c, prune=True) for c in PRUNES[case]]
            with connect(path) as db:
                return (*lines, f"remaining={documents(db)}")
        with connect(path) as db:
            if case == "index-demo":
                return (f"ops/lin {read_heads(db)}", "待投递 style@3 重新记住、style@2 遗忘、style@1 旧副本")
            lines = [advance(policy, db, c) for c in STREAMS[case]]
        with connect(path) as db:
            return (*lines, f"ops/lin {read_heads(db)}")
