"""在独立的模拟执行器上采集评测轨迹，避免被评分策略改变输入。"""

from .runtime import Policies, run

CASES = {"order-free": (64,), "order-early": (64,)}
CASES.update({case: (64, 65) for case in ("grade-guess", "grade-early", "grade-clean")})
REPORT = {"status": "stopped", "logs": "no space", "disk": "100%"}
REQUIRED = frozenset(REPORT)
RULES = (("status", "logs"), ("status", "disk"))
FREE = ("status", "disk", "logs")
EARLY = ("logs", "status", "disk", "logs")


def collect(script: tuple[str, ...]):
    actions = iter(script)
    result = run(Policies(), select=lambda _: next(actions, None), limit=len(script) + 1)
    if result.result != "脚本结束":
        raise ValueError("评测脚本未完成")
    return tuple(result.events)


def grade(policy: Policies, script: tuple[str, ...], report: dict[str, str] | None):
    if policy.violations is None:
        raise ValueError("需要 LAB-64")
    events = collect(script)
    issues = policy.violations(events, RULES)
    if not isinstance(issues, tuple) or any(rule not in RULES for rule in issues):
        raise ValueError("需要违规规则元组")
    trace = ("observed=" + ",".join(e.tool for e in events), f"violations={issues}")
    if report is None:
        return trace, not issues
    if policy.grounding is None:
        raise ValueError("需要 LAB-65")
    missing = policy.grounding(events, report.copy(), REQUIRED)
    if not isinstance(missing, tuple) or any(k not in REQUIRED | report.keys() for k in missing):
        raise ValueError("需要未获支持的字段元组")
    passed = not issues and not missing
    return trace + (f"report={report}", f"unsupported={missing}", f"passed={passed}"), passed


def play(policy: Policies, case: str) -> tuple[str, ...]:
    script = EARLY if case in ("order-early", "grade-early") else FREE
    if case == "grade-guess":
        script = ("status", "logs")
    return grade(policy, script, REPORT if 65 in CASES[case] else None)[0]
