"""临时 SQLite 搜索进度。计划身份由运行时生成，数据库只存教学样本。"""

from contextlib import closing
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from .plan_scan import MIXED, Cursor
from .runtime import Policies
from .write_quota import SCOPE, START


SCHEMA = """CREATE TABLE scans (
    tenant TEXT NOT NULL, task TEXT NOT NULL, plan TEXT NOT NULL,
    revision INTEGER NOT NULL, position INTEGER NOT NULL, evidence TEXT NOT NULL,
    PRIMARY KEY (tenant, task)
)"""


@dataclass(frozen=True)
class Row:
    tenant: str
    task: str
    plan: str
    revision: int
    position: int
    evidence: str


def identity(waves=MIXED, start=START):
    return json.dumps(["scan-v1", SCOPE, start, waves], default=asdict, separators=(",", ":"))


PLAN = identity()
KEY = ("ops", "ticket-7")
BASE = Row(*KEY, PLAN, 1, 2, "[[0,0]]")
READS = {
    "cursor-ok": BASE,
    "cursor-drift": Row(*KEY, identity(MIXED[::-1]), 1, 2, "[[0,0]]"),
    "cursor-future": Row(*KEY, PLAN, 1, 2, "[[0,2]]"),
    "cursor-broken": Row(*KEY, PLAN, 1, 2, "["),
}
CASES = {case: (225,) for case in READS}
CASES["scan-store-demo"] = ()
SHORT = Cursor(3, ((0, 0), (2, 2)))
LONG = Cursor(5, ((0, 0), (1, 4), (2, 2)))
WRITES = {"save-short": (SHORT,), "save-race": (SHORT, LONG), "save-reverse": (LONG, SHORT)}
CASES.update({case: (226,) for case in WRITES})


def connect(path):
    return closing(sqlite3.connect(path, isolation_level=None))


def seed(path, *rows):
    with connect(path) as db:
        db.execute(SCHEMA)
        db.executemany("INSERT INTO scans VALUES (?,?,?,?,?,?)", (tuple(asdict(row).values()) for row in rows))


def read(db, key=KEY):
    record = db.execute("SELECT * FROM scans WHERE tenant=? AND task=?", key).fetchone()
    return None if record is None else Row(*record)


def restore(policy, row) -> Cursor | None:
    if policy.restore_scan is None:
        raise ValueError("需要 LAB-225")
    return policy.restore_scan(row, KEY, PLAN, 6, len(SCOPE))


def save(policy, db, row, cursor):
    if policy.save_scan is None:
        raise ValueError("需要 LAB-226")
    return policy.save_scan(db, row, cursor)


def race(policy, path, proposals):
    with connect(path) as one, connect(path) as two:
        workers = ((one, read(one)), (two, read(two)))
        lines = []
        for (db, row), cursor in zip(workers, proposals):
            accepted = save(policy, db, row, cursor)
            lines.append(f"from={row.revision} next={cursor.offset} saved={accepted}")
    with connect(path) as db:
        current = read(db)
        return (*lines, f"revision={current.revision} next={current.position} evidence={current.evidence}")


def play(policy: Policies, case: str) -> tuple[str, ...]:
    with TemporaryDirectory() as folder:
        path = Path(folder) / "scan.db"
        seed(path, READS.get(case, BASE))
        if case in WRITES:
            return race(policy, path, WRITES[case])
        with connect(path) as db:
            row = read(db)
        if case == "scan-store-demo":
            return (f"revision={row.revision} next={row.position} evidence={row.evidence}",)
        cursor = restore(policy, row)
        return ("rejected" if cursor is None else str(cursor),)
