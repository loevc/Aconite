"""同进程角色协作。采集器保管原始事件，交接只传可公开的观察。"""

from dataclasses import dataclass, replace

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
class Delivery:
    ticket: str
    version: int
    body: str
    refs: tuple[int, ...]
    attempt: int


def receive(policy: Policies, messages: tuple[Delivery, ...]) -> tuple[str, ...]:
    """每次演练使用全新的单消费者内存收件箱。"""
    if policy.delivery is None:
        raise ValueError("投递演练需要完成 LAB-20")
    inbox = {}
    lines = []
    for message in messages:
        action = policy.delivery(tuple(inbox.values()), message)
        key = (message.ticket, message.version)
        if action == "accept":
            if key in inbox:
                raise ValueError("不能覆盖同一版本")
            inbox[key] = message
        elif action not in ("duplicate", "conflict"):
            raise ValueError("未知投递决策")
        lines.append(f"投递 {message.attempt} {action}，收件箱 {len(inbox)} 条")
        if action == "conflict":
            break
    return tuple(lines)


@dataclass(frozen=True)
class Case:
    hidden: frozenset[int] = frozenset()
    limit: int = 4
    expected: tuple[Event, ...] = ()
    review: bool = False
    injected: Assessment | None = None
    extra: int | None = None
    redelivery: bool = False


CASES = {
    "redelivery": Case(expected=DISK, review=True, redelivery=True),
    "refill": Case(limit=1, expected=DISK, review=True, extra=2),
    "short": Case(limit=1, expected=DISK, review=True, extra=1),
    "sealed": Case(frozenset({2}), expected=DISK, review=True, extra=2),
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
    if case.extra is not None:
        numbers.add(19)
    if case.redelivery:
        numbers.add(20)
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


def analyze(policy: Policies, case: Case, packet: tuple[Evidence, ...]) -> Assessment:
    draft = case.injected
    if draft is None:
        if policy.assess is None:
            raise ValueError("分析假设需要先完成 LAB-17")
        draft = policy.assess(case.expected, packet)
    if not isinstance(draft, Assessment):
        raise ValueError("分析角色必须返回 Assessment")
    return draft


def collaborate(policy: Policies, case: Case) -> tuple[str, ...]:
    state = run(Policies(), limit=case.limit)
    remaining = case.extra
    lines = [f"采集尝试 {len(state.attempts)} 次"]
    while True:
        packet = handoff(policy, tuple(state.events), case.hidden)
        lines.extend(f"交接 [{item.ref}] {item.event.tool} {item.event.value}" for item in packet)
        if not case.expected:
            break
        draft = analyze(policy, case, packet)
        if not case.review:
            lines.append(f"分析草稿 {draft}")
            break
        if policy.review is None:
            raise ValueError("发布复核需要先完成 LAB-18")
        action = policy.review(case.expected, packet, draft)
        if action not in ("publish", "hold", "reject"):
            raise ValueError("复核动作无效")
        lines.append(f"复核动作 {action}")
        if action == "publish":
            lines.append(f"通过复核的假设 {case.expected} 依据 {draft.refs}")
            if case.redelivery:
                original = Delivery("DB-7", 1, str(case.expected), draft.refs, 1)
                messages = (original, replace(original, attempt=2),
                            replace(original, attempt=3, body="被改写的报告"))
                lines.extend(receive(policy, messages))
        if action != "hold" or remaining is None:
            break
        if policy.followup is None:
            raise ValueError("补查需要先完成 LAB-19")
        attempted = frozenset(state.attempts)
        allowed = frozenset(event.tool for event in case.expected) & {"status", "logs", "disk"}
        tool = policy.followup(action, draft, attempted, allowed, remaining)
        if tool is None:
            lines.append(f"停止补查，剩余额度 {remaining}")
            break
        if (remaining <= 0 or draft.verdict != "incomplete" or type(tool) is not str
                or tool not in allowed or tool in attempted or tool not in draft.missing):
            raise ValueError("补查请求越界")
        extra = run(Policies(), select=lambda _: tool, limit=1)
        state.attempts.extend(extra.attempts)
        state.events.extend(extra.events)
        remaining -= 1
        lines.append(f"补查 {tool}，剩余额度 {remaining}")
    return tuple(lines)
