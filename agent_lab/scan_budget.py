"""以物理尝试次数为单位的搜索预算，每次演练使用独立的临时文件。"""

from pathlib import Path
from tempfile import TemporaryDirectory

from .plan_scan import MIXED, batch
from .runtime import Policies
from .scan_store import BASE, KEY, connect, read, reopen, restore, save, seed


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
FAULTS = {"attempt-ok": None, "attempt-debit": "debit", "attempt-probe": "probe", "attempt-save": "save"}
STEPS = (219, 222, 223, 225, 226, 228, 229)
CASES.update({case: STEPS for case in FAULTS})
RESTARTS = {
    "budget-finish": (4, ("save",)),
    "budget-pause": (4, ("probe",)),
    "budget-replay": (6, ("debit", "probe", "save")),
}
CASES.update({case: (*STEPS, 230) for case in RESTARTS})
AUDITS = {
    "ledger-jump": (5, (("a", 2), ("b", 4))),
    "ledger-repeat": (3, (("a", 2), ("b", 2))),
    "ledger-gap": (4, (("a", 2),)),
}
CASES.update({case: (230,) for case in AUDITS})
CASES["ledger-demo"] = ()


class Interrupted(RuntimeError):
    """脚本模拟指定动作完成后进程失去回执。"""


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


def attempt(policy, path, token, limit, fault):
    if policy.scan_attempt is None:
        raise ValueError("需要 LAB-229")
    with connect(path) as db:
        row = read(db)
        cursor = restore(policy, row)
        if cursor is None:
            raise ValueError("游标无效")
        stage = "debit"
        proposed = None

        def finish(name, following):
            nonlocal stage
            stage = following
            if fault == name:
                stage = "interrupted"
                raise Interrupted(name)

        def charge():
            if stage != "debit" or cursor.offset >= 6:
                raise ValueError("不能重复或越界扣费")
            accepted = debit(policy, db, row, token, limit)
            finish("debit", "probe" if accepted else "denied")
            return accepted

        def probe():
            nonlocal proposed
            if stage != "probe":
                raise ValueError("探测未获授权")
            proposed = batch(policy, MIXED, cursor, 1)
            finish("probe", "save")
            return proposed

        def persist(candidate):
            if stage != "save" or candidate != proposed:
                raise ValueError("只能保存本次探测结果")
            accepted = save(policy, db, row, candidate)
            finish("save", "saved" if accepted else "stale")
            return accepted

        result = policy.scan_attempt(cursor.offset, 6, charge, probe, persist)
        if result != ("done" if cursor.offset == 6 else stage) or result not in ("saved", "stale", "denied", "done"):
            raise ValueError("动作未完成或回执不符")
        return result


def run_once(policy, path, token, limit, fault):
    try:
        result = attempt(policy, path, token, limit, fault)
    except Interrupted as exc:
        result = f"interrupted-{exc}"
    row = reopen(path)
    with connect(path) as db:
        spent = len(history(db))
    return result, row, spent


def audit(policy, position, records, limit):
    if policy.audit_attempts is None:
        raise ValueError("需要 LAB-230")
    return policy.audit_attempts(BASE.position, position, 6, records, limit)


def resume(policy, path, limit, faults):
    row = BASE
    lines = []
    for step in range(limit + 1):
        with connect(path) as db:
            records = history(db)
        cursor = restore(policy, row)
        if cursor is None:
            raise ValueError("恢复失败")
        decision = audit(policy, cursor.offset, records, limit)
        if decision in ("done", "pause", "conflict"):
            return (*lines, f"{decision} next={cursor.offset} spent={len(records)}/{limit}")
        if decision != "retry" or step >= limit or len(records) >= limit or cursor.offset >= 6:
            raise ValueError("恢复动作越界")
        fault = faults[step] if step < len(faults) else None
        result, row, spent = run_once(policy, path, f"try-{step}", limit, fault)
        lines.append(f"{result} next={row.position} spent={spent}/{limit}")
        if spent != len(records) + 1 or result in ("denied", "stale"):
            raise ValueError("单执行器演练的扣费或版本异常")
    raise ValueError("未按预算停机")


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "ledger-demo":
        return ("limit=4 start=2 total=6", "A: charged=2,3,4,5 next=6", "B: charged=2,2,3,4 next=5")
    if case in AUDITS:
        return (audit(policy, *AUDITS[case], 4),)
    with TemporaryDirectory() as folder:
        path = Path(folder) / "meter.db"
        initialize(path)
        if case in RESTARTS:
            return resume(policy, path, *RESTARTS[case])
        if case in FAULTS:
            result, row, spent = run_once(policy, path, "a", 1, FAULTS[case])
            return (f"{result} next={row.position} spent={spent}",)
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
