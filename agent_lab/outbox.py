"""临时 SQLite 发件箱。所有报告仅在本机演练。"""

from contextlib import closing, contextmanager
from dataclasses import dataclass, replace
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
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
    "retry-window": (20, 34, 35, 36, 37, 38),
    "retry-cutoff": (20, 34, 35, 36, 37, 38),
    "lost-ack": (20, 34, 35, 36, 37),
    "old-reply": (20, 34, 35, 36, 37),
    "body-conflict": (20, 34, 35, 36, 37),
    "outbox": (34,), "abort-report": (34,),
    "leased": (34, 35), "takeover": (34, 35),
    "late-ack": (34, 35, 36), "same-worker": (34, 35, 36),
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


def acknowledge(policy: Policies, path: Path, worker: str, generation: int, now: int) -> bool:
    if policy.ack is None:
        raise ValueError("确认投递需要 LAB-36")
    with store(path) as db, db:
        db.execute("BEGIN IMMEDIATE")
        result = policy.ack(db, "DB-7", 1, worker, generation, now)
        if type(result) is not bool:
            raise ValueError("确认策略必须返回布尔值")
        return result


def race(policy: Policies, path: Path, replacement: str) -> tuple[str, ...]:
    old = claim(policy, path, "A", 10)
    new = claim(policy, path, replacement, 15)
    if old is None or new is None:
        raise ValueError("无法建立两代租约")
    late = acknowledge(policy, path, "A", old, 16)
    current = acknowledge(policy, path, replacement, new, 17)
    with store(path) as db:
        sent, generation = db.execute("SELECT sent,generation FROM outbox").fetchone()
    return (f"旧确认 {late}，新确认 {current}", f"发送标记 {sent}，保留代次 {generation}")


@dataclass(frozen=True)
class Receipt:
    ticket: str
    version: int
    attempt: int
    status: str


def recover_delivery(policy: Policies, path: Path, case: str) -> tuple[str, ...]:
    if not (policy.delivery and policy.receipt and policy.ack):
        raise ValueError("投递恢复需要 LAB-20、34 至 37")
    first = claim(policy, path, "A", 10)
    if first is None:
        raise ValueError("首次领取失败")
    receiver = path.with_name("receiver.db")
    subprocess.run([sys.executable, "-m", "agent_lab.first_delivery",
                    str(path.resolve()), str(receiver.resolve())],
                   cwd=Path(__file__).resolve().parent.parent, check=True, timeout=15)
    current = claim(policy, path, "B", 15)
    if current is None:
        raise ValueError("接管失败")
    with store(path) as db:
        body, refs = db.execute("SELECT body, refs FROM reports WHERE ticket='DB-7' AND version=1").fetchone()
    outgoing = Delivery("DB-7", 1, body, tuple(json.loads(refs)), current)
    if case == "body-conflict":
        outgoing = replace(outgoing, body="模拟传输内容变化")
    with closing(sqlite3.connect(receiver)) as db:
        records = tuple(Delivery(t, v, b, tuple(json.loads(r)), a)
                        for t, v, b, r, a in db.execute("SELECT * FROM received"))
    decision = policy.delivery(records, outgoing)
    if decision not in ("duplicate", "conflict"):
        raise ValueError("接收端已存在同一业务键，不能重复插入")
    reply = Receipt(outgoing.ticket, outgoing.version, current, decision)
    if case in ("old-reply", "retry-window", "retry-cutoff"):
        reply = replace(reply, attempt=first, status="accept")
    confirmed = False
    if policy.receipt(outgoing, reply) is True:
        confirmed = acknowledge(policy, path, "B", current, 16)
    trace = [f"接收端已有 {len(records)} 条，重投判断 {decision}"]
    if case in ("retry-window", "retry-cutoff") and not confirmed:
        if policy.backoff is None:
            raise ValueError("重试调度需要 LAB-38")
        deadline = 21 if case == "retry-window" else 20
        with store(path) as db:
            expires = db.execute("SELECT expires FROM outbox WHERE ticket='DB-7' AND version=1").fetchone()[0]
        at = policy.backoff("stale", current, 16, expires, deadline)
        if at is None:
            trace.append("停止重投")
        else:
            if type(at) is not int or not max(16, expires) <= at < deadline:
                raise ValueError("调度时刻越界")
            third = claim(policy, path, "C", at)
            if third is None:
                raise ValueError("重投领取失败")
            retry = replace(outgoing, attempt=third)
            status = policy.delivery(records, retry)
            if status not in ("duplicate", "conflict"):
                raise ValueError("重投不能覆盖接收端")
            trace.append(f"时刻 {at} 第 {third} 代重投，接收端 {status}")
            reply = Receipt(retry.ticket, retry.version, third, status)
            current = third
            if policy.receipt(retry, reply) is True:
                confirmed = acknowledge(policy, path, "C", third, at)
    with store(path) as db:
        sent = db.execute("SELECT sent FROM outbox WHERE ticket='DB-7' AND version=1").fetchone()[0]
    trace.append(f"回执代次 {reply.attempt}，当前代次 {current}，确认 {confirmed}，发送标记 {sent}")
    return tuple(trace)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    with TemporaryDirectory() as root:
        path = Path(root) / "reports.db"
        try:
            publish(policy, path, interrupt=case == "abort-report")
        except Interrupted:
            status = "事务中断"
        else:
            status = "事务完成"
        if case in ("lost-ack", "old-reply", "body-conflict", "retry-window", "retry-cutoff"):
            return recover_delivery(policy, path, case)
        if case in ("late-ack", "same-worker"):
            return race(policy, path, "A" if case == "same-worker" else "B")
        if case in ("leased", "takeover"):
            first = claim(policy, path, "A", 10)
            second = claim(policy, path, "B", 14 if case == "leased" else 15)
            return (f"A 领取代次 {first}", f"B 领取代次 {second}")
        with store(path) as db:
            reports = db.execute("SELECT count(*) FROM reports").fetchone()[0]
            pending = db.execute("SELECT count(*) FROM outbox WHERE sent = 0").fetchone()[0]
        return (status, f"已保存报告 {reports}，待投递 {pending}")
