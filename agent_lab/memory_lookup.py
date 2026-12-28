"""先从排序服务拿编号，再在本地 SQLite 读取来源。正文只在最终交付时读取。"""

from pathlib import Path
from tempfile import TemporaryDirectory

from .memory_forget import HISTORIES, LIN, select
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
RANK_PAGES = (("summary-v1", "missing"), ("missing", "summary-v1"), ("table", "lang"))
REFILLS = {
    "refill-late": ("forget-late", 1, 3),
    "refill-short": ("forget-late", 1, 2),
    "refill-early": ("forget-before", 1, 3),
    "refill-sparse": ("forget-before", 2, 3),
    "refill-zero": ("forget-before", 0, 3),
}
CASES.update({name: (251, 252, 257, 258) for name in REFILLS})
CASES.update({
    "lookup-wal-demo": (),
    "lookup-pinned": (259,),
    "lookup-outer": (259,),
    "lookup-refill": (251, 252, 257, 258, 259),
})


def evict(path):
    # 模拟索引淘汰，不改变用户授权或偏好版本。
    with connect(path) as writer:
        writer.execute("PRAGMA busy_timeout=500")
        writer.execute("DELETE FROM docs WHERE tenant=? AND user=? AND doc=?", (LIN.tenant, LIN.user, "lang"))


def interleave(policy, path, reader, case):
    before = documents(reader)
    outer = case == "lookup-outer"
    if outer:
        reader.execute("BEGIN")
        documents(reader)

    def scan():
        evict(path)
        if case == "lookup-refill":
            keys, _ = refill(policy, reader, HISTORIES["forget-late"], RANK_PAGES, 1, 3)
            return keys
        return documents(reader)

    if case == "lookup-wal-demo":
        during = scan()
    else:
        if policy.snapshot_lookup is None:
            raise ValueError("需要 LAB-259")
        during = policy.snapshot_lookup(reader, scan)
        if reader.in_transaction != outer:
            raise ValueError("读事务归属错误")
    if outer:
        reader.rollback()
    return (f"before={before}", f"result={during}", f"after={documents(reader)}")


def load(policy, db, keys):
    if policy.load_hits is None:
        raise ValueError("需要 LAB-257")
    hits = policy.load_hits(db, LIN, keys)
    if any(h.owner != LIN or h.key not in keys or any(r.owner != LIN for r in h.refs) for h in hits):
        raise ValueError("越界的记忆来源")
    return hits


def refill(policy, db, changes, pages, limit, budget):
    if policy.refill_hits is None:
        raise ValueError("需要 LAB-258")
    fetched = set()
    permitted = {key for page in pages[:budget] for key in page} if limit else set()
    selected = ()

    def fetch(keys):
        if not set(keys) <= permitted or len(selected) >= limit:
            raise ValueError("禁止查询预算外候选")
        if not keys or len(keys) != len(set(keys)) or fetched.intersection(keys):
            raise ValueError("禁止空查或重复查询")
        fetched.update(keys)
        return load(policy, db, keys)

    def choose(hits):
        nonlocal selected
        selected = select(policy, changes, hits, limit)
        return selected

    keys, scanned = policy.refill_hits(pages, limit, budget, fetch, choose)
    if type(scanned) is not int or not 0 <= scanned <= min(len(pages), budget):
        raise ValueError("页数超出预算")
    if fetched != {key for page in pages[:scanned] for key in page} or keys != selected:
        raise ValueError("页数或结果与检索记录不符")
    return keys, scanned


def play(policy: Policies, case: str) -> tuple[str, ...]:
    with TemporaryDirectory() as folder:
        path = Path(folder) / "memory.db"
        seed(path)
        with connect(path) as db:
            if case in ("lookup-wal-demo", "lookup-pinned", "lookup-outer", "lookup-refill"):
                db.execute("PRAGMA journal_mode=WAL")
                db.execute("PRAGMA query_only=ON")
                return interleave(policy, path, db, case)
            db.execute("PRAGMA query_only=ON")
            if case in REFILLS:
                history, limit, budget = REFILLS[case]
                keys, scanned = refill(policy, db, HISTORIES[history], RANK_PAGES, limit, budget)
                return (f"pages={scanned}/{budget} selected={','.join(keys) or '-'}",)
            if case == "lookup-demo":
                return (f"ranked={RANKED}", f"stored={documents(db)}")
            hits = load(policy, db, PAGES[case])
            return tuple(f"{h.key} " + ",".join(f"{r.slot}@{r.version}" for r in h.refs) for h in hits) or ("empty",)
