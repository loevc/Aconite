"""多调用流使用本地教学协议，模型与工具共享调用 ID。"""

from dataclasses import dataclass

from .dialogue import Call
from .runtime import Policies


@dataclass(frozen=True)
class Part:
    slot: int
    kind: str
    text: str = ""


@dataclass(frozen=True)
class Proposal:
    key: str
    raw: str


PARTS = (Part(1, "open", "disk-2"), Part(0, "open", "logs-1"),
         Part(0, "data", '{"tool":"lo'), Part(1, "data", '{"tool":"disk",'),
         Part(1, "data", '"host":"db-a"}'), Part(1, "close"),
         Part(0, "data", 'gs","host":"db-a"}'), Part(0, "close"))
STREAMS = {"slots-full": PARTS, "slots-cut": PARTS[:-1],
           "slots-late": (*PARTS, Part(1, "data", " "))}
CASES = {case: (145,) for case in STREAMS}
CASES["slots-demo"] = ()
COSTS = {"logs": 2, "disk": 1, "status": 1}
FOREIGN = (*PARTS[:4], Part(1, "data", '"host":"db-b"}'), *PARTS[5:])
PLANS = {"slots-ready": (PARTS, 3), "slots-budget": (PARTS, 2), "slots-foreign": (FOREIGN, 3)}
CASES.update({case: (145, 146) for case in PLANS})


def plan(policy, parts, budget):
    if policy.preflight_calls is None:
        raise ValueError("需要 LAB-146")
    proposals = collect(policy, parts)
    calls = policy.preflight_calls(proposals, "db-a", COSTS.copy(), budget)
    if (not isinstance(calls, tuple) or any(not isinstance(c, Call) or c.tool not in COSTS for c in calls)
            or tuple(c.key for c in calls) != tuple(p.key for p in proposals)
            or sum(COSTS[c.tool] for c in calls) > budget):
        raise ValueError("调用计划不完整、越权或超出预算")
    return calls


def collect(policy, parts):
    if policy.collect_slots is None:
        raise ValueError("需要 LAB-145")
    result = policy.collect_slots(iter(parts), 64)
    if not isinstance(result, tuple) or not result or any(not isinstance(p, Proposal) for p in result):
        raise ValueError("需要非空提议元组")
    return result


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in PLANS:
        calls = plan(policy, *PLANS[case])
        return tuple(f"{c.key} {c.tool} cost={COSTS[c.tool]}" for c in calls)
    if case == "slots-demo":
        return tuple(f"slot={p.slot} {p.kind} {p.text}".rstrip() for p in PARTS)
    return tuple(f"{p.key} {p.raw}" for p in collect(policy, STREAMS[case]))
