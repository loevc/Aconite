"""固定时刻发送诊断摘要。补查工具只消耗虚拟毫秒和点数。"""

from dataclasses import dataclass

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
         "fallback-late": (127, 10, 6), "fallback-none": (110, 3, 2)}
CASES.update({case: (181, 182) for case in PLANS})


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


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "launch-demo":
        return (f"now=110 report={REPORT} age_limit=10",
                *(f"{r.name} latency={r.fastest}..{r.slowest} lag<={r.lag} "
                  f"cost={r.cost} success={r.success}%" for r in ROUTES))
    if case in PLANS:
        slots = plan(policy, *PLANS[case])
        return (" -> ".join(f"{s.name}@{s.start}" for s in slots) or "no plan",)
    bounds = windows(policy, *WINDOWS[case])
    return tuple(f"{key}={span}" for key, span in bounds.items())
