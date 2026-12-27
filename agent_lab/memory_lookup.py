"""先从排序服务拿编号，再在本地 SQLite 读取来源。正文只在最终交付时读取。"""

from pathlib import Path
from tempfile import TemporaryDirectory

from .memory_forget import LIN
from .memory_index import connect, documents, seed
from .runtime import Policies


RANKED = ("summary-v1", "table", "lang")
PAGES = {
    "lookup-order": RANKED,
    "lookup-missing": ("missing", "lang", "summary-v3"),
    "lookup-repeat": ("table", "lang", "table"),
    "lookup-blank": (),
}
CASES = {key: (257,) for key in PAGES}
CASES["lookup-demo"] = ()


def load(policy, db, keys):
    if policy.load_hits is None:
        raise ValueError("需要 LAB-257")
    hits = policy.load_hits(db, LIN, keys)
    if any(h.owner != LIN or h.key not in keys or any(r.owner != LIN for r in h.refs) for h in hits):
        raise ValueError("越界的记忆来源")
    return hits


def play(policy: Policies, case: str) -> tuple[str, ...]:
    with TemporaryDirectory() as folder:
        path = Path(folder) / "memory.db"
        seed(path)
        with connect(path) as db:
            db.execute("PRAGMA query_only=ON")
            if case == "lookup-demo":
                return (f"ranked={RANKED}", f"stored={documents(db)}")
            hits = load(policy, db, PAGES[case])
            return tuple(f"{h.key} " + ",".join(f"{r.slot}@{r.version}" for r in h.refs) for h in hits) or ("empty",)
