"""固定时刻发送诊断摘要。补查工具只消耗虚拟毫秒和点数。"""

from dataclasses import dataclass

from .freshness import Decision, GROUPS, Ping, Sample, candidates
from .runtime import Policies


@dataclass(frozen=True)
class Route:
    name: str
    fastest: int
    slowest: int
    lag: int
    cost: int
    success: int


DIRECT = Route("direct", 5, 7, 1, 3, 90)
RELAY = Route("relay", 2, 4, 2, 2, 80)
MIRROR = Route("mirror", 1, 2, 5, 1, 50)
ROUTES = (MIRROR, RELAY, DIRECT)
REPORT = 130
WINDOWS = {"launch-normal": (110, 10), "launch-strict": (110, 3), "launch-late": (127, 10)}
CASES = {case: (181,) for case in WINDOWS}
CASES["launch-demo"] = ()
PLANS = {"fallback-full": (110, 10, 6), "fallback-save": (110, 10, 3),
         "fallback-late": (127, 10, 6), "fallback-unaffordable": (110, 3, 2)}
CASES.update({case: (181, 182) for case in PLANS})
REPORTS = {
    "timed-cache": (30, 6, None),
    "timed-first": (10, 6, "direct"),
    "timed-last": (10, 6, "relay"),
    "timed-miss": (10, 3, None),
    "timed-poor": (3, 2, None),
}
CASES.update({case: tuple(range(178, 184)) for case in REPORTS})


@dataclass(frozen=True)
class Slot:
    name: str
    start: int


def plan(policy, now, limit, budget):
    bounds = windows(policy, now, limit)
    if policy.fallback_plan is None:
        raise ValueError("需要 LAB-182")
    slots = policy.fallback_plan(ROUTES, bounds.copy(), budget)
    remaining = {r.name: r for r in ROUTES}
    for slot in slots:
        route = remaining.pop(slot.name, None)
        span = bounds.get(slot.name)
        if route is None or span is None or route.cost > budget:
            raise ValueError("工具不可选、重复或超支")
        if type(slot.start) is not int or not max(now, span[0]) <= slot.start <= span[1]:
            raise ValueError("启动时间越界或与上次调用重叠")
        now = slot.start + route.slowest
        budget -= route.cost
    return slots


def windows(policy, now, limit):
    if policy.launch_window is None:
        raise ValueError("需要 LAB-181")
    return {r.name: policy.launch_window(r, now, REPORT, limit) for r in ROUTES}


def report(policy, limit, budget, winner):
    if policy.timed_report is None:
        raise ValueError("需要 LAB-183")
    trace = []
    pending = None
    received = None
    initial = GROUPS["newest-late"]

    def judge(samples):
        if samples != (initial if received is None else (*initial, received)):
            raise ValueError("请使用完整的实际观测记录")
        rows = candidates(policy, samples)
        if rows is None or policy.freshness_decision is None:
            raise ValueError("请检查 LAB-178 至 LAB-180")
        verdict = policy.freshness_decision(rows, REPORT, limit)
        trace.append(f"at {REPORT}: {verdict.reason}")
        return verdict

    def schedule():
        nonlocal pending
        if pending is not None:
            raise ValueError("本轮只能规划一次")
        slots = plan(policy, 110, limit, budget)
        pending = list(slots)
        return slots

    def fetch(slot):
        nonlocal received, budget
        if received is not None or not pending or slot != pending[0]:
            raise ValueError("调用顺序与备用计划不符")
        pending.pop(0)
        route = next(r for r in ROUTES if r.name == slot.name)
        budget -= route.cost
        end = slot.start + route.slowest
        outcome = "ok" if route.name == winner else "timeout"
        trace.append(f"{route.name} {slot.start}..{end} {outcome} balance={budget}")
        if outcome == "ok":
            received = Sample(route.name, "42%", end - route.lag, end, (Ping(end, end, end),))
        return received

    result = policy.timed_report(initial, judge, schedule, fetch)
    if not isinstance(result, Decision):
        raise ValueError("需要返回 Decision")
    if result.reason == "observed" and result.ages is not None:
        low, high = result.ages
        return (*trace, f"disk={result.value} age=[{low},{high}]")
    return (*trace, f"recheck: {result.reason}")


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "launch-demo":
        return (f"now=110 report={REPORT} age_limit=10",
                *(f"{r.name} latency={r.fastest}..{r.slowest} lag<={r.lag} "
                  f"cost={r.cost} success={r.success}%" for r in ROUTES))
    if case in PLANS:
        slots = plan(policy, *PLANS[case])
        return (" -> ".join(f"{s.name}@{s.start}" for s in slots) or "no plan",)
    if case in REPORTS:
        return report(policy, *REPORTS[case])
    bounds = windows(policy, *WINDOWS[case])
    return tuple(f"{key}={span}" for key, span in bounds.items())
