"""多调用流使用本地教学协议，模型与工具共享调用 ID。"""

from dataclasses import dataclass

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


def collect(policy, parts):
    if policy.collect_slots is None:
        raise ValueError("需要 LAB-145")
    result = policy.collect_slots(iter(parts), 64)
    if not isinstance(result, tuple) or not result or any(not isinstance(p, Proposal) for p in result):
        raise ValueError("需要非空提议元组")
    return result


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "slots-demo":
        return tuple(f"slot={p.slot} {p.kind} {p.text}".rstrip() for p in PARTS)
    return tuple(f"{p.key} {p.raw}" for p in collect(policy, STREAMS[case]))
