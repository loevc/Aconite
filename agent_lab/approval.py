"""诊断报告的人工介入演练，身份和时钟由本地场景注入。"""

from dataclasses import dataclass

from .runtime import Event, Policies, run


@dataclass(frozen=True)
class Proposal:
    destination: str
    refs: tuple[int, ...]


@dataclass(frozen=True)
class Source:
    ref: int
    level: str


CASES = {"summary-only": (49,), "review-logs": (49,), "outside": (49,)}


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
    return (f"目标 {proposal.destination}，请求引用 {proposal.refs}", f"路由 {route}")
