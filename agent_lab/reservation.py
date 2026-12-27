"""两个执行器通过独立的 SQLite 连接争取一次只读工具调用。"""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier

from .runtime import Policies, run

CASES = {name: (82,) for name in ("reserve-race", "reserve-mismatch", "reserve-restart")}


@dataclass(frozen=True)
class Receipt:
    task: str
    request: str
    tool: str
    status: str
    value: str | None = None


DONE = Receipt("job", "r2", "logs", "done", "no space")
PENDING = Receipt("job", "r2", "logs", "pending")
FAILED = Receipt("job", "r2", "logs", "failed")
FOREIGN = Receipt("other", "r2", "logs", "done", "busy")
# 同一快照的已读页，以及是否读完最后一页
HISTORY = {
    "recover-done": (((FOREIGN, DONE), (PENDING, DONE)), True),
    "recover-partial": (((FOREIGN, DONE),), False),
    "recover-clash": (((FOREIGN, DONE), (FAILED,)), True),
    "recover-missing": (((FOREIGN, PENDING),), True),
}
CASES.update({case: (82, 83) for case in HISTORY})


@dataclass(frozen=True)
class Page:
    snapshot: str
    cursor: str
    following: str | None
    receipts: tuple[Receipt, ...]


HEAD = Page("v1", "start", "p2", (DONE,))
CHAINS = {
    "pages-end": (HEAD, Page("v1", "p2", None, ())),
    "pages-pause": (HEAD,),
    "pages-drift": (HEAD, Page("v2", "p2", None, (FAILED,))),
    "pages-loop": (HEAD, Page("v1", "p2", "start", ())),
}
CASES.update({case: (82, 83, 84) for case in CHAINS})
READS = {
    "fetch-full": ("pages-end", 3),
    "fetch-limit": ("pages-end", 1),
    "fetch-cycle": ("pages-loop", 3),
    "fetch-zero": ("pages-end", 0),
}
CASES.update({case: (82, 83, 84, 85) for case in READS})


def read_pages(policy: Policies, case: str):
    if policy.paginate is None:
        raise ValueError("需要 LAB-85")
    source, limit = READS[case]
    catalog = {page.cursor: page for page in CHAINS[source]}
    seen = []
    verdict = "partial"
    checked = 0

    def fetch(cursor):
        if verdict != "partial" or checked != len(seen) or len(seen) >= limit:
            raise ValueError("取页超限或上一页尚未通过校验")
        expected = seen[-1].following if seen else "start"
        if cursor != expected or cursor not in catalog:
            raise ValueError("未按游标取页")
        seen.append(catalog[cursor])
        return seen[-1]

    def validate(prefix):
        nonlocal verdict, checked
        if checked == len(seen) or prefix != tuple(seen):
            raise ValueError("必须逐页校验实际前缀")
        checked = len(seen)
        verdict = policy.pagechain(prefix)
        return verdict

    chain = policy.paginate(fetch, validate, limit)
    if chain != tuple(seen) or checked != len(seen):
        raise ValueError("返回页与校验记录不符")
    if verdict == "partial" and len(seen) < limit:
        raise ValueError("无故提前停止取页")
    return chain, verdict

SCHEMA = """
CREATE TABLE dispatch (
    task TEXT NOT NULL,
    request TEXT NOT NULL,
    tool TEXT NOT NULL,
    owner TEXT,
    PRIMARY KEY (task, request)
)
"""


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if policy.acquire is None:
        raise ValueError("需要 LAB-82")
    previous = "A" if case == "reserve-restart" or 83 in CASES[case] else None
    workers = (("A", "logs"), ("B", "disk" if case == "reserve-mismatch" else "logs"))
    ready = Barrier(2, timeout=5)
    with TemporaryDirectory() as folder:
        path = Path(folder) / "requests.db"
        with closing(sqlite3.connect(path, isolation_level=None)) as db:
            db.execute(SCHEMA)
            db.execute("INSERT INTO dispatch VALUES ('job', 'r2', 'logs', ?)", (previous,))

        def compete(pair):
            worker, tool = pair
            with closing(sqlite3.connect(path, isolation_level=None)) as conn:
                ready.wait()
                won = policy.acquire(conn, "job", "r2", tool, worker)
                if type(won) is not bool or conn.in_transaction:
                    raise ValueError("需要已提交的布尔结果")
                return won

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = tuple(pool.map(compete, workers))
        with closing(sqlite3.connect(path)) as db:
            rows = db.execute("SELECT task, request, tool, owner FROM dispatch").fetchall()

    winners = [pair for pair, won in zip(workers, results) if won]
    if len(winners) != int(previous is None):
        raise ValueError("新占位数量错误")
    owner = previous or winners[0][0]
    if rows != [("job", "r2", "logs", owner)] or any(tool != "logs" for _, tool in winners):
        raise ValueError("占位与授权记录不符")
    if not winners:
        trace = (f"owner={owner}", "tools=", "reconcile")
        if 83 in CASES[case]:
            if policy.recover is None:
                raise ValueError("需要 LAB-83")
            if 84 in CASES[case]:
                if policy.pagechain is None:
                    raise ValueError("需要 LAB-84")
                if case in READS:
                    chain, verdict = read_pages(policy, case)
                    trace += ("fetched=" + ",".join(page.cursor for page in chain),)
                else:
                    chain = CHAINS[case]
                    verdict = policy.pagechain(chain)
                if verdict == "invalid":
                    return trace + ("chain=invalid",)
                if verdict not in ("complete", "partial"):
                    raise ValueError("未知分页状态")
                complete = verdict == "complete"
                if complete and (not chain or chain[-1].following is not None):
                    raise ValueError("未到末页")
                if any(page.snapshot != chain[0].snapshot for page in chain):
                    raise ValueError("禁止合并不同快照")
                trace += (f"chain={verdict}",)
                pages = tuple(page.receipts for page in chain)
            else:
                pages, complete = HISTORY[case]
            key = rows[0][:3]
            decision = policy.recover(key, pages, complete)
            if not isinstance(decision, tuple) or len(decision) != 2:
                raise ValueError("需要对账状态和值")
            status, value = decision
            if status == "done":
                expected = Receipt(*key, "done", value)
                if not complete or not isinstance(value, str) or not any(expected in page for page in pages):
                    raise ValueError("恢复结果缺少完整快照或对应回执")
                allowed = (Receipt(*key, "pending"), expected)
                if any(r.task == key[0] and r.request == key[1] and r not in allowed
                       for page in pages for r in page):
                    raise ValueError("矛盾回执不能恢复为成功")
            elif status not in ("unknown", "conflict", "failed") or value is not None:
                raise ValueError("无效的对账结果")
            trace += (f"pages={len(pages)} complete={complete}", f"status={status}")
            if status == "done":
                trace += (f"recovered={value}",)
        return trace
    state = run(Policies(), select=lambda _: winners[0][1], limit=1)
    return (f"owner={owner}", "tools=" + ",".join(state.attempts))
