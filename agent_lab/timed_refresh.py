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


def windows(policy, now, limit):
    if policy.launch_window is None:
        raise ValueError("需要 LAB-181")
    return {r.name: policy.launch_window(r, now, REPORT, limit) for r in ROUTES}


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "launch-demo":
        return (f"now=110 report={REPORT} age_limit=10",
                *(f"{r.name} latency={r.fastest}..{r.slowest} lag<={r.lag} "
                  f"cost={r.cost} success={r.success}%" for r in ROUTES))
    bounds = windows(policy, *WINDOWS[case])
    return tuple(f"{key}={span}" for key, span in bounds.items())
