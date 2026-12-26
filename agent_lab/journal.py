"""临时 SQLite 事件日志。每次演练独占目录，连接关闭后可重新打开。"""

from contextlib import closing, contextmanager
from dataclasses import dataclass, replace
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from .runtime import Event, Policies, run


@dataclass(frozen=True)
class Entry:
    task: str
    seq: int
    event: Event


SCHEMA = """
CREATE TABLE IF NOT EXISTS journal (
    task TEXT NOT NULL,
    seq INTEGER NOT NULL CHECK (seq > 0),
    tool TEXT NOT NULL,
    value TEXT NOT NULL,
    PRIMARY KEY (task, seq)
);
"""


@contextmanager
def connect(path=":memory:"):
    with closing(sqlite3.connect(path, isolation_level=None)) as db:
        db.executescript(SCHEMA)
        yield db


def read(db, task: str) -> tuple[Entry, ...]:
    rows = db.execute("SELECT seq, tool, value FROM journal WHERE task = ? ORDER BY seq", (task,))
    return tuple(Entry(task, seq, Event(tool, value)) for seq, tool, value in rows)


CASES = {"journal": (29,), "collision": (29,)}


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if policy.append is None:
        raise ValueError("日志写入需要 LAB-29")
    first = Entry("DB-7", 1, run(Policies(), limit=1).events[0])
    again = first if case == "journal" else replace(first, event=Event("status", "running"))
    actions = []
    with TemporaryDirectory() as folder:
        path = Path(folder) / "agent.db"
        for item in (first, again):
            with connect(path) as db, db:
                db.execute("BEGIN IMMEDIATE")
                actions.append(policy.append(db, item))
        with connect(path) as reader:
            saved = read(reader, first.task)
    return (f"写入结果 {actions}", f"重连后 {saved}")
