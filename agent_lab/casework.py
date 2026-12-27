"""综合工单。每条规则只能支持其明确写出的结论。"""

from dataclasses import dataclass

from .runtime import Event, Policies, run


@dataclass(frozen=True)
class Rule:
    conclusion: str
    requires: tuple[Event, ...]


@dataclass(frozen=True)
class Finding:
    status: str
    missing: tuple[str, ...]
    citations: tuple[int, ...]


STOPPED = Event("status", "stopped")
SPACE = Event("logs", "no space")
FULL = Event("disk", "100%")
RULES = (
    Rule("疑似磁盘已满导致停服", (STOPPED, SPACE, FULL)),
    Rule("停服且磁盘已满，原因待查", (STOPPED, FULL)),
    Rule("停服并出现空间告警，原因待查", (STOPPED, SPACE)),
)
SAMPLES = {
    "rule-partial": (STOPPED, SPACE),
    "rule-corrected": (STOPPED, SPACE, FULL, Event("disk", "60%")),
    "rule-supported": (FULL, STOPPED, SPACE),
}
CASES = {case: (98,) for case in SAMPLES}
PRICES = {"status": 1, "logs": 2, "disk": 3}
TARGETS = {
    "target-full": (5, frozenset(PRICES)),
    "target-limited": (2, frozenset(PRICES)),
    "target-private": (5, frozenset({"status", "disk"})),
    "target-none": (1, frozenset(PRICES)),
}
CASES.update({case: (98, 99) for case in TARGETS})
TICKETS = {
    "ticket-full": (6, frozenset(PRICES), None),
    "ticket-timeout": (6, frozenset(PRICES), "logs"),
    "ticket-private": (6, frozenset({"status", "disk"}), None),
    "ticket-tight": (3, frozenset(PRICES), None),
    "ticket-empty": (2, frozenset(PRICES), None),
}
CASES.update({case: (98, 99, 100) for case in TICKETS})
CASES["ticket-demo"] = ()


def assess(policy, rule, events):
    if policy.evaluate is None:
        raise ValueError("需要 LAB-98")
    finding = policy.evaluate(rule, events)
    if not isinstance(finding, Finding) or finding.status not in ("blocked", "pending", "supported"):
        raise ValueError("无效的规则判定")
    if any(type(i) is not int or not 1 <= i <= len(events) for i in finding.citations):
        raise ValueError("引用位置越界")
    if finding.status == "supported":
        if finding.missing or tuple(events[i - 1] for i in finding.citations) != rule.requires:
            raise ValueError("证据与结论不符")
        if any(any(e.tool == events[i - 1].tool for e in events[i:]) for i in finding.citations):
            raise ValueError("引用已被后续观察替代")
    return finding


def choose(policy, events, budget, allowed):
    if policy.target is None:
        raise ValueError("需要 LAB-99")
    findings = tuple(assess(policy, rule, events) for rule in RULES)
    prices = {k: v for k, v in PRICES.items() if k in allowed}
    index = policy.target(findings, prices.copy(), budget)
    if index is None:
        return None
    if type(index) is not int or not 0 <= index < len(RULES):
        raise ValueError("无效的规则下标")
    selected = findings[index]
    if selected.status == "blocked" or not set(selected.missing) <= prices.keys():
        raise ValueError("结论不可达")
    if sum(prices[k] for k in selected.missing) > budget:
        raise ValueError("补查超出预算")
    return index, selected


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "ticket-demo":
        return demo()
    if case in TICKETS:
        return ticket(policy, *TICKETS[case])
    if case in TARGETS:
        budget, allowed = TARGETS[case]
        events = tuple(run(Policies(), limit=1).events)
        target = choose(policy, events, budget, allowed)
        if target is None:
            return ("target=none",)
        index, selected = target
        return (f"target={index} {RULES[index].conclusion}", f"missing={selected.missing}")
    finding = assess(policy, RULES[0], SAMPLES[case])
    return (f"status={finding.status}", f"missing={finding.missing}", f"citations={finding.citations}")


def ticket(policy, budget, allowed, failure):
    if policy.orchestrate is None:
        raise ValueError("需要 LAB-100")
    prices = {k: v for k, v in PRICES.items() if k in allowed}
    unused = prices.copy()
    observed = []
    trace = [f"工单 数据库连不上，禁止重启。预算 {budget} 点"]
    left = budget
    planned = False
    target = None

    def plan(events, remaining, available):
        nonlocal planned, target
        if planned or events != tuple(observed) or remaining != left or available != frozenset(unused):
            raise ValueError("规划输入与执行记录不符")
        target = choose(policy, events, remaining, available)
        planned = True
        return target

    def probe(tool):
        nonlocal planned, left
        if not planned or target is None or target[1].status != "pending" or not target[1].missing:
            raise ValueError("当前没有补查任务")
        if tool != target[1].missing[0] or tool not in unused or unused[tool] > left:
            raise ValueError("工具与计划、授权或余额不符")
        planned = False
        left -= unused.pop(tool)
        faults = {tool: "timeout"} if tool == failure else {}
        state = run(Policies(), select=lambda _: tool, failures=faults, limit=1)
        if not state.events:
            trace.append(f"{tool} 超时，剩余 {left} 点")
            return None
        event = state.events[0]
        observed.append(event)
        trace.append(f"[{len(observed)}] {tool} → {event.value}，剩余 {left} 点")
        return event

    result = policy.orchestrate(prices.copy(), budget, plan, probe)
    if not planned:
        raise ValueError("结束前必须根据最新现场重新规划")
    if target is None and result is None:
        return tuple(trace + ["证据不足，转人工复核"])
    if target is None or target[1].status != "supported" or type(result) is not int or result != target[0]:
        raise ValueError("结论尚未获得支持")
    citations = ",".join(map(str, target[1].citations))
    return tuple(trace + [f"{RULES[result].conclusion} [{citations}]"])


def demo() -> tuple[str, ...]:
    """只播放两份固定脚本，模拟工具仍由正式执行器调用。"""
    lines = ["离线演示 · 调用顺序与报告均为预录样本"]
    for case, script in (("ticket-timeout", ("status", "logs", "disk")),
                         ("ticket-private", ("status", "disk"))):
        budget, allowed, failure = TICKETS[case]
        actions = iter(script)
        state = run(Policies(), select=lambda _: next(actions, None),
                    guard=lambda tool, _: tool in allowed, on_failure=lambda _: (),
                    failures={failure: "timeout"} if failure else {})
        lines.append(f"{case} 预算 {budget} 点")
        observations = iter(enumerate(state.events, 1))
        for name in state.attempts:
            if name in state.failed:
                lines.append(f"  {name} → 超时")
            else:
                index, event = next(observations)
                lines.append(f"  [{index}] {event.tool} → {event.value}")
        left = budget - sum(PRICES[name] for name in state.attempts)
        lines.append(f"  调用 {','.join(state.attempts)}，剩余 {left} 点")
        lines.append(f"  {RULES[1].conclusion} [1,2]")
    return tuple(lines)
