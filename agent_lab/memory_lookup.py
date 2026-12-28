"""先从排序服务拿编号，再在本地 SQLite 读取来源。正文只在最终交付时读取。"""

from pathlib import Path
from tempfile import TemporaryDirectory

from .memory_forget import HISTORIES, LIN, SNAPSHOTS, Selection, Store, select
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
RETRIES = {
    "lookup-retry": (1, 4),
    "lookup-tight": (1, 3),
    "lookup-churn": (2, 7),
    "lookup-steady": (0, 4),
    "lookup-skip": (1, 0),
}
CASES.update({name: (251, 252, 257, 258, 259, 260) for name in RETRIES})
CASES["lookup-budget-demo"] = ()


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


def lookup_and_attach(policy, db, changes, budget):
    if policy.lookup_budget is None or policy.snapshot_lookup is None:
        raise ValueError("需要 LAB-259 和 LAB-260")
    store = Store(changes)
    pending = None
    remaining = budget

    def prepare(available):
        nonlocal pending, remaining
        if pending is not None or store.context is not None or remaining <= 0 or available != remaining:
            raise ValueError("检索次序或剩余页数错误")
        revision = store.revision
        history = SNAPSHOTS[revision].changes
        spent = []

        def scan():
            if spent:
                raise ValueError("同一快照不能重复扫描")
            keys, pages = refill(policy, db, history, RANK_PAGES, 1, available)
            spent.append(pages)
            return keys

        keys = policy.snapshot_lookup(db, scan)
        if db.in_transaction or not spent or not 1 <= spent[0] <= available:
            raise ValueError("快照未释放或计费异常")
        remaining -= spent[0]
        pending = Selection(revision, keys)
        store.trace.append(f"revision={revision} pages={spent[0]} left={remaining}")
        return pending, spent[0]

    def commit(choice):
        nonlocal pending
        if pending is None or choice != pending:
            raise ValueError("只能提交本次检索的选择")
        pending = None
        return store.commit(choice)

    result = policy.lookup_budget(budget, prepare, commit)
    if pending is not None or result is not (store.context is not None) or (not result and remaining):
        raise ValueError("提交记录与策略结果不一致")
    return (*store.trace, *(store.context or ("不附加偏好",)))


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "lookup-budget-demo":
        return ("首次读取 1 页后用户撤销了表格偏好。", "重新检索要读到第 3 页才能找到中文偏好。",
                "分别给 3 页和 4 页总预算，预测最终上下文。")
    with TemporaryDirectory() as folder:
        path = Path(folder) / "memory.db"
        seed(path)
        with connect(path) as db:
            if case in RETRIES:
                db.execute("PRAGMA journal_mode=WAL")
                db.execute("PRAGMA query_only=ON")
                return lookup_and_attach(policy, db, *RETRIES[case])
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
