"""临时 SQLite 发件箱。所有报告仅在本机演练。"""

from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from .journal import connect
from .runtime import Policies, run
from .team import Delivery


SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS reports (
    ticket TEXT NOT NULL,
    version INTEGER NOT NULL,
    body TEXT NOT NULL,
    refs TEXT NOT NULL,
    PRIMARY KEY (ticket, version)
);
CREATE TABLE IF NOT EXISTS outbox (
    ticket TEXT NOT NULL,
    version INTEGER NOT NULL,
    owner TEXT,
    expires INTEGER NOT NULL DEFAULT 0,
    generation INTEGER NOT NULL DEFAULT 0,
    sent INTEGER NOT NULL DEFAULT 0 CHECK (sent IN (0, 1)),
    PRIMARY KEY (ticket, version),
    FOREIGN KEY (ticket, version) REFERENCES reports(ticket, version)
);
"""


@contextmanager
def store(path=":memory:"):
    with connect(path) as db:
        db.executescript(SCHEMA)
        yield db


def report() -> Delivery:
    state = run(Policies())
    body = "，".join(f"{e.tool}={e.value}" for e in state.events)
    return Delivery("DB-7", 1, body, tuple(range(1, len(state.events) + 1)), 1)


class Interrupted(RuntimeError):
    """模拟提交前发生故障。"""


def publish(policy: Policies, path: Path, *, interrupt=False):
    if policy.enqueue is None:
        raise ValueError("报告入队需要 LAB-34")
    item = report()
    with store(path) as db, db:
        db.execute("BEGIN IMMEDIATE")
        policy.enqueue(db, item)
        if not db.in_transaction:
            raise ValueError("入队策略提前结束了事务")
        if interrupt:
            raise Interrupted


CASES = {
    "outbox": (34,), "abort-report": (34,),
    "leased": (34, 35), "takeover": (34, 35),
}


def claim(policy: Policies, path: Path, worker: str, now: int) -> int | None:
    if policy.claim is None:
        raise ValueError("领取任务需要 LAB-35")
    with store(path) as db, db:
        db.execute("BEGIN IMMEDIATE")
        generation = policy.claim(db, "DB-7", 1, worker, now, 5)
        if generation is not None and (type(generation) is not int or generation < 1):
            raise ValueError("无效的租约代次")
        return generation


def play(policy: Policies, case: str) -> tuple[str, ...]:
    with TemporaryDirectory() as root:
        path = Path(root) / "reports.db"
        try:
            publish(policy, path, interrupt=case == "abort-report")
        except Interrupted:
            status = "事务中断"
        else:
            status = "事务完成"
        if case in ("leased", "takeover"):
            first = claim(policy, path, "A", 10)
            second = claim(policy, path, "B", 14 if case == "leased" else 15)
            return (f"A 领取代次 {first}", f"B 领取代次 {second}")
        with store(path) as db:
            reports = db.execute("SELECT count(*) FROM reports").fetchone()[0]
            pending = db.execute("SELECT count(*) FROM outbox WHERE sent = 0").fetchone()[0]
        return (status, f"已保存报告 {reports}，待投递 {pending}")
