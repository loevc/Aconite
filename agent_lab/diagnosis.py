"""同一现场的多种解释。预测表只代表本练习的假设空间。"""

from dataclasses import dataclass

from src.aconite.llm.response import DoneReason, LLMResponse

from .runtime import Event, InvalidTurn, Policies, run


@dataclass(frozen=True)
class Cause:
    name: str
    predictions: tuple[Event, ...]


def cause(name, status, logs, disk):
    return Cause(name, (Event("status", status), Event("logs", logs), Event("disk", disk)))


CAUSES = (
    cause("storage", "stopped", "no space", "100%"),
    cause("quota", "stopped", "no space", "60%"),
    cause("deploy", "stopped", "invalid", "100%"),
    cause("stale", "running", "invalid", "60%"),
)
CASES = {"cause-pair": (86,), "cause-full": (86,), "cause-open": (86,)}
PRICES = (("status", 1), ("logs", 2), ("disk", 3))
PLANS = {"probe-six": (6, PRICES), "probe-five": (5, PRICES),
         "probe-discount": (3, (("status", 2), ("logs", 2), ("disk", 1)))}
CASES.update({case: (86, 87) for case in PLANS})
PANELS = {"panel-five": 5, "panel-four": 4}
CASES.update({case: (86, 88) for case in PANELS})
REPORTS = ("diagnose-ok", "diagnose-guess", "diagnose-wrong", "diagnose-early", "diagnose-cut")
CASES.update({case: (1, 42, 65, 86, 89) for case in REPORTS})
CASES["diagnosis-demo"] = ()


def remaining(policy, catalog, events):
    if policy.possible is None:
        raise ValueError("需要 LAB-86")
    names = policy.possible(catalog, events)
    by_name = {item.name: item for item in catalog}
    if not isinstance(names, tuple) or any(type(n) is not str or n not in by_name for n in names):
        raise ValueError("未知候选原因")
    if len(set(names)) != len(names):
        raise ValueError("重复原因")
    return tuple(by_name[name] for name in names)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "diagnosis-demo":
        return demo()
    if case in REPORTS:
        return report_run(policy, case)
    if case in PANELS:
        return panel_run(policy, PANELS[case])[0]
    if case in PLANS:
        return investigate(policy, *PLANS[case])
    catalog = CAUSES[1:] if case == "cause-open" else CAUSES
    state = run(Policies(), limit=2 if case == "cause-pair" else 3)
    options = remaining(policy, catalog, tuple(state.events))
    trace = tuple(f"{e.tool}={e.value}" for e in state.events)
    return trace + ("possible=" + ",".join(o.name for o in options),)


def investigate(policy, budget, prices):
    if policy.distinguish is None:
        raise ValueError("需要 LAB-87")
    trace = []
    unused = dict(prices)

    def select(events):
        nonlocal budget
        options = remaining(policy, CAUSES, events)
        trace.append(f"left={budget} possible=" + ",".join(o.name for o in options))
        tool = policy.distinguish(options, tuple(unused.items()), budget)
        if tool is None:
            return None
        if type(tool) is not str or tool not in unused or unused[tool] > budget:
            raise ValueError("检查重复、未知或超出预算")
        budget -= unused.pop(tool)
        return tool

    state = run(Policies(), select=select, limit=len(prices) + 1)
    return tuple(trace) + ("tools=" + ",".join(state.attempts),)


def panel_run(policy, budget):
    if policy.panel is None:
        raise ValueError("需要 LAB-88")
    plan = policy.panel(CAUSES, PRICES, budget)
    if plan is None:
        return ("panel=unavailable", "tools="), ()
    costs = dict(PRICES)
    if not isinstance(plan, tuple) or any(type(name) is not str or name not in costs for name in plan):
        raise ValueError("非法检查组合")
    if len(set(plan)) != len(plan) or sum(costs[name] for name in plan) > budget:
        raise ValueError("重复检查或超过预算")
    signatures = {frozenset(e for e in item.predictions if e.tool in plan) for item in CAUSES}
    if len(signatures) != len(CAUSES):
        raise ValueError("检查组合无法区分所有原因")
    script = iter(plan)
    state = run(Policies(), select=lambda _: next(script, None), limit=len(plan) + 1)
    events = tuple(state.events)
    options = remaining(policy, CAUSES, events)
    return ("tools=" + ",".join(state.attempts),
            "possible=" + ",".join(o.name for o in options)), events


def report_run(policy, case):
    if not all((policy.decode, policy.accept, policy.grounding, policy.possible, policy.publish)):
        raise ValueError("需要 LAB-01、42、65、86 和 89")
    actions = ['{"tool":"logs"}']
    report = {"logs": "no space"}
    if case not in ("diagnose-guess", "diagnose-early"):
        actions.append('{"tool":"disk"}')
    if case != "diagnose-early":
        report["disk"] = "100%"
    actions.append('{"finish":true}')
    claim = "quota" if case == "diagnose-wrong" else "storage"
    trace = []

    def decide(history):
        index = len(history)
        reason = DoneReason.LENGTH if case == "diagnose-cut" and index == 1 else DoneReason.STOP
        reply = LLMResponse("offline", actions[index], done_reason=reason)
        trace.append(f"model={reply.content} reason={reason.name}")
        try:
            return policy.accept(reply, "offline")
        except ValueError as exc:
            raise InvalidTurn from exc

    def finish(events):
        options = tuple(item.name for item in remaining(policy, CAUSES, events))
        missing = policy.grounding(events, report.copy(), frozenset({"logs"}))
        verdict = policy.publish(claim, options, missing)
        if verdict not in ("unsupported", "unexplained", "ambiguous", "contradicted", "publish"):
            raise ValueError("未知报告决策")
        if verdict == "publish" and (missing or options != (claim,)):
            raise ValueError("报告缺少唯一且有证据的解释")
        trace.extend((f"claim={claim} report={report}", f"possible={options} unsupported={missing}"))
        return verdict

    runtime = Policies(decode=policy.decode, report=finish)
    state = run(runtime, decide=decide, guard=lambda tool, _: tool in ("logs", "disk"), limit=len(actions))
    return tuple(trace) + ("tools=" + ",".join(state.attempts), f"result={state.result}")


def demo() -> tuple[str, ...]:
    """只重放两条固定轨迹，不调用学员策略。"""
    trace = ["离线演示 · 每组预算 5 点，模型动作、候选和核验结论均为预录样本"]
    samples = (
        ("逐步检查", ("status", "logs"), ("storage,quota,deploy", "storage,quota"), "ambiguous"),
        ("固定组合", ("logs", "disk"), ("storage,quota", "storage"), "publish"),
    )
    prices = dict(PRICES)
    for title, script, expected, verdict in samples:
        trace.append(title)
        actions = iter(script)
        state = run(Policies(), select=lambda _: next(actions, None), limit=3)
        left = 5
        for event, names in zip(state.events, expected, strict=True):
            left -= prices[event.tool]
            trace.append(f"  {event.tool} → {event.value}  剩余 {left} 点  候选 {names}")
        trace.append(f"  finish → 断言 storage  核验 {verdict}")
    return tuple(trace)
