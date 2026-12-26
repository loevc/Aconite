"""离线工具目录，描述开销和评分均为教学数据。"""

from dataclasses import dataclass

from .runtime import Event, Policies, SAMPLES, SCRIPT, SelectionStopped, run


@dataclass(frozen=True)
class Card:
    name: str
    domain: str
    cost: int
    score: int


REGISTRY = (
    Card("status", "db", 3, 5),
    Card("restart", "db", 1, 99),
    Card("logs", "db", 3, 6),
    Card("disk", "host", 5, 9),
)
READ_ONLY = frozenset({"status", "logs", "disk"})


@dataclass(frozen=True)
class Hint:
    trigger: Event
    domain: str


HINTS = (Hint(Event("logs", "no space"), "host"),)


@dataclass(frozen=True)
class Request:
    user: str
    ticket: str
    resource: str
    tool: str


@dataclass(frozen=True)
class Grant:
    request: Request
    start: int
    end: int
    revoked: bool = False


def request_for(tool: str) -> Request:
    return Request("lin", "DB-7", "host-a" if tool == "disk" else "db-a", tool)


def snapshot(now: int, change: str) -> tuple[Grant, ...]:
    return (
        Grant(request_for("status"), 0, 10),
        Grant(request_for("logs"), 0, 10, revoked=change == "revoke" and now >= 2),
        Grant(request_for("disk"), 0, 3 if change == "expire" else 10),
    )


@dataclass(frozen=True)
class Case:
    budget: int
    domains: tuple[str, ...] = ("db", "host")
    expansions: int | None = None
    change: str | None = None
    audit_mode: str | None = None


CASES = {
    "audit": Case(6, expansions=1, change="revoke", audit_mode="normal"),
    "audit-gap": Case(6, expansions=1, change="none", audit_mode="drop"),
    "audit-failure": Case(6, expansions=1, change="none", audit_mode="failure"),
    "granted": Case(6, expansions=1, change="none"),
    "revoked": Case(6, expansions=1, change="revoke"),
    "expired": Case(6, expansions=1, change="expire"),
    "catalog": Case(6),
    "narrow": Case(5),
    "db-only": Case(12, ("db",)),
    "expand": Case(6, expansions=1),
    "no-credit": Case(6, expansions=0),
    "scoped": Case(6, ("db",), expansions=1),
}


def lessons(case: Case) -> set[int]:
    numbers = {2, 3, 4, 25, 26} if case.expansions is not None else {25}
    if case.change is not None:
        numbers.add(27)
    if case.audit_mode:
        numbers.add(28)
    return numbers


def discover(policy: Policies, domains: tuple[str, ...], budget: int) -> tuple[Card, ...]:
    if policy.pack is None:
        raise ValueError("目录选择需要先完成 LAB-25")
    pool = tuple(card for card in REGISTRY if card.domain in domains
                 and card.name in READ_ONLY and card.name in SAMPLES)
    names = policy.pack(pool, budget)
    if type(names) is not tuple or any(type(name) is not str for name in names):
        raise ValueError("工具名必须组成元组")
    selected = tuple(card for card in pool if card.name in names)
    if tuple(card.name for card in selected) != names or sum(c.cost for c in selected) > budget:
        raise ValueError("工具越界、顺序错误或描述超额")
    return selected


def play(policy: Policies, case: Case) -> tuple[str, ...]:
    if case.expansions is not None:
        return diagnose(policy, case)
    cards = discover(policy, case.domains, case.budget)
    return (f"可见工具 {tuple(c.name for c in cards)}",
            f"描述开销 {sum(c.cost for c in cards)}/{case.budget}，总分 {sum(c.score for c in cards)}")


def diagnose(policy: Policies, case: Case) -> tuple[str, ...]:
    if case.change is not None and policy.permit is None:
        raise ValueError("执行授权需要先完成 LAB-27")
    if policy.expand is None or case.expansions is None:
        raise ValueError("领域再发现需要先完成 LAB-26")
    allowed = frozenset(case.domains)
    if "db" not in allowed:
        raise ValueError("缺少初始数据库领域")
    visited = ["db"]
    remaining = case.expansions
    cards = discover(policy, ("db",), case.budget)

    def select(history):
        nonlocal cards, remaining
        # 脚本提议只代表所需能力，未发现时不能直接执行。
        _, tool = SCRIPT[history[-1] if history else None]
        if tool is None:
            return None
        while tool not in {c.name for c in cards}:
            domain = policy.expand(history, HINTS, allowed, frozenset(visited), remaining)
            if domain is None:
                raise SelectionStopped("缺少可用工具")
            if type(domain) is not str or domain not in allowed or domain in visited or not remaining:
                raise ValueError("领域再发现越界")
            visited.append(domain)
            remaining -= 1
            cards = discover(policy, (domain,), case.budget)
        return tool

    def guard(tool, step):
        return policy.permit(request_for(tool), snapshot(step, case.change), step)

    failures = {"logs": "denied"} if case.audit_mode == "failure" else None
    state = run(policy, select=select, guard=guard if case.change is not None else None,
                failures=failures)
    lines = (f"已访问领域 {visited}，剩余发现额度 {remaining}", f"调用顺序 {state.attempts}",
             state.result)
    if case.audit_mode:
        if policy.audit is None:
            raise ValueError("审计回放需要完成 LAB-28")
        exported = tuple(state.audit)
        if case.audit_mode == "drop":
            exported = tuple(e for e in exported if (e.step, e.phase) != (2, "dispatch"))
        lines += tuple(f"{e.step} {e.tool} {e.phase}" for e in exported)
        lines += (f"审计异常步骤 {policy.audit(exported)}",)
    return lines
