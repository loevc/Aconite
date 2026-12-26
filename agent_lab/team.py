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
class Assessment:
    verdict: str
    refs: tuple[int, ...]
    missing: tuple[str, ...] = ()


DISK = (Event("status", "stopped"), Event("logs", "no space"), Event("disk", "100%"))


@dataclass(frozen=True)
class Case:
    hidden: frozenset[int] = frozenset()
    limit: int = 4
    expected: tuple[Event, ...] = ()
    review: bool = False
    injected: Assessment | None = None


CASES = {
    "handoff": Case(),
    "private": Case(frozenset({2})),
    "support": Case(expected=DISK),
    "gap": Case(frozenset({2}), expected=DISK),
    "conflict": Case(expected=(Event("status", "running"),)),
    "review": Case(expected=DISK, review=True),
    "hold": Case(frozenset({2}), expected=DISK, review=True),
    "forged": Case(frozenset({2}), expected=DISK, review=True,
                   injected=Assessment("supported", (1, 2, 3))),
}


def lessons(case: Case) -> set[int]:
    numbers = {16}
    if case.expected and case.injected is None:
        numbers.add(17)
    if case.review:
        numbers.add(18)
    return numbers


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
    lines = (f"采集尝试 {len(state.attempts)} 次",) + tuple(
        f"交接 [{item.ref}] {item.event.tool} {item.event.value}" for item in packet
    )
    if not case.expected:
        return lines
    draft = case.injected
    if draft is None:
        if policy.assess is None:
            raise ValueError("分析假设需要先完成 LAB-17")
        draft = policy.assess(case.expected, packet)
    if not isinstance(draft, Assessment):
        raise ValueError("分析角色必须返回 Assessment")
    if not case.review:
        return lines + (f"分析草稿 {draft}",)
    if policy.review is None:
        raise ValueError("发布复核需要先完成 LAB-18")
    action = policy.review(case.expected, packet, draft)
    if action not in ("publish", "hold", "reject"):
        raise ValueError("复核动作无效")
    lines += (f"复核动作 {action}",)
    if action == "publish":
        lines += (f"通过复核的假设 {case.expected} 依据 {draft.refs}",)
    return lines
