"""诊断报告的人工介入演练，身份和时钟由本地场景注入。"""

from dataclasses import dataclass, replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from src.aconite.runtime.human import Ticket, decide, pause, resume
from src.aconite.runtime.state import Phase, Task

from .outbox import Interrupted, store
from .runtime import Event, Policies, run
from .team import Delivery


@dataclass(frozen=True)
class Vote:
    ticket_id: str
    actor: str
    approve: bool


@dataclass(frozen=True)
class Proposal:
    destination: str
    refs: tuple[int, ...]


@dataclass(frozen=True)
class Source:
    ref: int
    level: str


CASES = {
    **{name: (49, 50, 51, 53) for name in ("two-person", "self-vote", "veto")},
    "once": (34, 49, 50, 51, 52),
    "review-rollback": (34, 49, 50, 51, 52),
    **{name: (49, 50, 51) for name in (
        "approve", "decline", "approval-expired", "review-stale", "review-revoked", "wrong-reviewer")},
    "summary-only": (49,), "review-logs": (49,), "outside": (49,),
    "snapshot": (49, 50), "edited": (49, 50), "retarget": (49, 50),
}


REVIEWS = """
CREATE TABLE reviews (
    id TEXT PRIMARY KEY NOT NULL, task TEXT NOT NULL, version INTEGER NOT NULL,
    reviewer TEXT NOT NULL, payload TEXT NOT NULL, expires REAL NOT NULL,
    used INTEGER NOT NULL DEFAULT 0 CHECK (used IN (0, 1))
);
"""


def register(db, ticket: Ticket):
    db.execute("INSERT INTO reviews VALUES (?, ?, ?, ?, ?, ?, 0)",
               (ticket.id, ticket.key, ticket.version, ticket.reviewer, ticket.payload, ticket.expires))


def consume_once(policy: Policies, path: Path, ticket: Ticket, now: float, interrupt: bool) -> str:
    with store(path) as db, db:
        db.execute("BEGIN IMMEDIATE")
        if policy.consume(db, ticket, now) is not True:
            db.rollback()
            return "拒绝消费"
        action = json.loads(ticket.payload)
        if action["destination"] != "local" or not db.in_transaction:
            raise ValueError("投递目标或事务状态错误")
        item = Delivery(ticket.key, ticket.version, action["body"], tuple(action["refs"]), 1)
        policy.enqueue(db, item)
        if not db.in_transaction:
            raise ValueError("入队策略提前结束了事务")
        if interrupt:
            raise Interrupted
        return "消费并入队"


def replay_approval(policy: Policies, ticket: Ticket, now: float, fault: bool) -> tuple[str, ...]:
    if policy.consume is None or policy.enqueue is None:
        raise ValueError("审批消费需要 LAB-34、52")
    with TemporaryDirectory() as root:
        path = Path(root) / "approval.db"
        with store(path) as db:
            db.executescript(REVIEWS)
            register(db, ticket)
        try:
            first = consume_once(policy, path, ticket, now, fault)
        except Interrupted:
            first = "模拟中断"
        second = consume_once(policy, path, ticket, now + 1, False)
        with store(path) as db:
            used = db.execute("SELECT used FROM reviews").fetchone()[0]
            pending = db.execute("SELECT count(*) FROM outbox WHERE sent=0").fetchone()[0]
        return (f"第一次 {first}，第二次 {second}", f"消费标记 {used}，待投递 {pending}")


def classify(events: tuple[Event, ...]) -> tuple[Source, ...]:
    levels = {"status": "public", "disk": "public", "logs": "restricted"}
    return tuple(Source(i, levels.get(item.tool, "unknown")) for i, item in enumerate(events, 1))


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if policy.route is None:
        raise ValueError("人工介入路由需要 LAB-49")
    events = tuple(run(Policies()).events)
    proposal = Proposal("external" if case == "outside" else "local",
                        (1, 3) if case == "summary-only" else (1, 2, 3))
    route = policy.route(proposal, classify(events))
    if route not in ("allow", "pause", "deny"):
        raise ValueError("未知的人工介入路由")
    lines = (f"目标 {proposal.destination}，请求引用 {proposal.refs}", f"路由 {route}")
    if route != "pause" or 50 not in CASES[case]:
        return lines
    if policy.match is None:
        raise ValueError("快照校验需要 LAB-50")
    action = {"destination": proposal.destination, "refs": list(proposal.refs),
              "body": "，".join(events[i - 1].value for i in proposal.refs)}
    task = Task("DB-7", "生成诊断报告", Phase.RUNNING, version=1)
    waiting, ticket = pause(task, "reviewer", action, expires=20)
    candidate = dict(reversed(action.items()))
    if case == "edited":
        candidate["body"] = "替换后的正文"
    elif case == "retarget":
        candidate["destination"] = "external"
    lines += (f"暂停版本 {waiting.version}",)
    if policy.match(ticket, candidate) is not True:
        return lines + ("操作已变更，拒绝恢复",)
    lines += ("快照一致",)
    if 51 not in CASES[case]:
        return lines
    if policy.verdict is None:
        raise ValueError("恢复判断需要 LAB-51")
    approved = case != "decline"
    if 53 in CASES[case]:
        if policy.quorum is None:
            raise ValueError("双人复核需要 LAB-53")
        first = Vote(ticket.id, "lin", True)
        votes = (first, Vote(ticket.id, "yan", True))
        if case == "self-vote":
            votes = (first, first, Vote(ticket.id, "owner", True))
        elif case == "veto":
            votes += (Vote(ticket.id, "mei", False),)
        reviewers = frozenset({"lin", "yan", "mei", "owner"})
        result = policy.quorum(ticket.id, "owner", reviewers, votes, 2)
        if result == "wait":
            return lines + ("继续等待，未恢复",)
        if result not in ("approve", "veto"):
            raise ValueError("未知的复核结论")
        approved = result == "approve"
    reviewer = "other" if case == "wrong-reviewer" else "reviewer"
    try:
        decision = decide(ticket, reviewer, approved, 12)
    except PermissionError:
        return lines + ("审批身份不符",)
    current = replace(waiting, version=3) if case == "review-stale" else waiting
    now = 20 if case == "approval-expired" else 15
    allowed = case != "review-revoked"
    action = policy.verdict(current, ticket, decision, now, allowed)
    if action in ("stale", "renew", "invalid", "denied"):
        return lines + (f"恢复被阻止 {action}",)
    if action not in ("resume", "cancel") or (action == "resume") != decision.approved:
        raise ValueError("策略与人工决定不符")
    try:
        updated = resume(current, decision, now, lambda _: allowed)
    except (RuntimeError, PermissionError, TimeoutError) as exc:
        raise ValueError("项目运行时拒绝本次恢复") from exc
    lines += (f"工单 {updated.phase.value}，版本 {updated.version}",)
    if 52 in CASES[case] and updated.phase == Phase.RUNNING:
        lines += replay_approval(policy, ticket, now, case == "review-rollback")
    return lines
