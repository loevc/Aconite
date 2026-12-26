"""同进程角色协作。采集器保管原始事件，交接只传可公开的观察。"""

from dataclasses import dataclass

from .runtime import Event, Policies, run


@dataclass(frozen=True)
class Header:
    ref: int
    tool: str
    shareable: bool


@dataclass(frozen=True)
class Evidence:
    ref: int
    event: Event


@dataclass(frozen=True)
class Case:
    hidden: frozenset[int] = frozenset()
    limit: int = 4


CASES = {"handoff": Case(), "private": Case(frozenset({2}))}
LESSONS = {"handoff": {16}, "private": {16}}


def handoff(policy: Policies, events: tuple[Event, ...], hidden: frozenset[int]):
    if policy.share is None:
        raise ValueError("证据交接需要先完成 LAB-16")
    headers = tuple(Header(i, event.tool, i not in hidden) for i, event in enumerate(events, 1))
    refs = policy.share(headers)
    if (type(refs) is not tuple
            or any(type(i) is not int or not 1 <= i <= len(events) or i in hidden for i in refs)
            or refs != tuple(sorted(set(refs)))):
        raise ValueError("交接引用不合法")
    return tuple(Evidence(i, events[i - 1]) for i in refs)


def collaborate(policy: Policies, case: Case) -> tuple[str, ...]:
    # 固定采集过程，避免把半成品报告或模型对话递交给下游。
    state = run(Policies(), limit=case.limit)
    packet = handoff(policy, tuple(state.events), case.hidden)
    return (f"采集尝试 {len(state.attempts)} 次",) + tuple(
        f"交接 [{item.ref}] {item.event.tool} {item.event.value}" for item in packet
    )
