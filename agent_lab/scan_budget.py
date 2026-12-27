"""以物理尝试次数为单位的搜索预算，每次演练使用独立的临时文件。"""

from pathlib import Path
from tempfile import TemporaryDirectory

from .runtime import Policies
from .scan_store import BASE, KEY, connect, read, seed


LEDGER = """CREATE TABLE attempts (
    tenant TEXT NOT NULL, task TEXT NOT NULL, token TEXT NOT NULL, position INTEGER NOT NULL,
    PRIMARY KEY (tenant, task, token)
)"""
CHARGES = {
    "debit-repeat": (2, ("a", "a", "b")),
    "debit-empty": (0, ("a",)),
    "debit-retry": (1, ("a", "b")),
}
CASES = {case: (228,) for case in CHARGES}
CASES["debit-demo"] = ()


def initialize(path):
    seed(path, BASE)
    with connect(path) as db:
        db.execute(LEDGER)


def history(db, key=KEY):
    return tuple(db.execute(
        "SELECT token,position FROM attempts WHERE tenant=? AND task=? ORDER BY rowid", key
    ))


def debit(policy, db, row, token, limit):
    if policy.debit_scan is None:
        raise ValueError("需要 LAB-228")
    return policy.debit_scan(db, row, token, limit)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    with TemporaryDirectory() as folder:
        path = Path(folder) / "meter.db"
        initialize(path)
        if case == "debit-demo":
            with connect(path) as db:
                db.execute("INSERT INTO attempts VALUES (?,?,?,?)", (*KEY, "a", BASE.position))
            with connect(path) as db:
                return (f"next={read(db).position} charged={history(db)}",)
        limit, tokens = CHARGES[case]
        lines = []
        for token in tokens:
            with connect(path) as db:
                granted = debit(policy, db, read(db), token, limit)
                lines.append(f"token={token} granted={granted} spent={len(history(db))}/{limit}")
        return tuple(lines)
