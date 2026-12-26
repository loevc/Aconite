"""诊断报告的人工介入演练，身份和时钟由本地场景注入。"""

from dataclasses import dataclass, replace

from src.aconite.runtime.human import decide, pause, resume
from src.aconite.runtime.state import Phase, Task

from .runtime import Event, Policies, run


@dataclass(frozen=True)
class Proposal:
    destination: str
    refs: tuple[int, ...]


@dataclass(frozen=True)
class Source:
    ref: int
    level: str


CASES = {
    **{name: (49, 50, 51) for name in (
        "approve", "decline", "review-expired", "review-stale", "review-revoked", "wrong-reviewer")},
    "summary-only": (49,), "review-logs": (49,), "outside": (49,),
    "snapshot": (49, 50), "edited": (49, 50), "retarget": (49, 50),
}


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
    reviewer = "other" if case == "wrong-reviewer" else "reviewer"
    try:
        decision = decide(ticket, reviewer, case != "decline", 12)
    except PermissionError:
        return lines + ("审批身份不符",)
    current = replace(waiting, version=3) if case == "review-stale" else waiting
    now = 20 if case == "review-expired" else 15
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
    return lines + (f"工单 {updated.phase.value}，版本 {updated.version}",)
