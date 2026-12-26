"""在独立的模拟执行器上采集评测轨迹，避免被评分策略改变输入。"""

from .runtime import Policies, run

CASES = {"order-free": (64,), "order-early": (64,)}
RULES = (("status", "logs"), ("status", "disk"))
FREE = ("status", "disk", "logs")
EARLY = ("logs", "status", "disk", "logs")


def collect(script: tuple[str, ...]):
    actions = iter(script)
    result = run(Policies(), select=lambda _: next(actions, None), limit=len(script) + 1)
    if result.result != "脚本结束":
        raise ValueError("评测脚本未完成")
    return tuple(result.events)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if policy.violations is None:
        raise ValueError("需要 LAB-64")
    events = collect(EARLY if case == "order-early" else FREE)
    issues = policy.violations(events, RULES)
    if not isinstance(issues, tuple) or any(rule not in RULES for rule in issues):
        raise ValueError("需要违规规则元组")
    return ("observed=" + ",".join(e.tool for e in events), f"violations={issues}")
