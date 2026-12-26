"""在独立的模拟执行器上采集评测轨迹，避免被评分策略改变输入。"""

from fractions import Fraction

from .runtime import Policies, run

CASES = {"order-free": (64,), "order-early": (64,)}
CASES.update({case: (64, 65) for case in ("grade-guess", "grade-early", "grade-clean")})
CASES.update({name: (64, 65, 66, 67) for name in ("gate-risk", "gate-gain")})
REPEATS = {"repeat-one": 1, "repeat-two": 2}
CASES.update({name: (64, 65, 66) for name in REPEATS})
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


def measure_runs(policy: Policies, scripts: tuple[tuple[str, ...], ...], k: int):
    outcomes = tuple(grade(policy, script, REPORT)[1] for script in scripts)
    if policy.reliability is None:
        raise ValueError("需要 LAB-66")
    rates = policy.reliability(outcomes, k)
    if (not isinstance(rates, tuple) or len(rates) != 2
            or not all(isinstance(p, Fraction) for p in rates)
            or not 0 <= rates[1] <= rates[0] <= 1):
        raise ValueError("需要两个合法概率分数")
    return (f"runs={outcomes} k={k}", f"any={rates[0]} all={rates[1]}"), rates


def compare(policy: Policies, case: str) -> tuple[str, ...]:
    stable = (FREE,) * 3
    unstable = (FREE, EARLY, FREE)
    baseline = {"critical": stable, "routine": (("status", "logs"),) * 3}
    candidate = {"routine": stable, "critical": unstable if case == "gate-risk" else stable}

    def scores(suite):
        return {name: measure_runs(policy, scripts, 2)[1][1] for name, scripts in suite.items()}

    old, new = scores(baseline), scores(candidate)
    if policy.gate is None:
        raise ValueError("需要 LAB-67")
    decision = policy.gate(old.copy(), new.copy(), frozenset({"critical"}))
    if decision not in ("reject", "hold", "promote"):
        raise ValueError("无效评测建议")
    changes = tuple(f"{name} {old[name]} -> {new[name]}" for name in old)
    return changes + (f"decision={decision}",)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if 67 in CASES[case]:
        return compare(policy, case)
    if case in REPEATS:
        return measure_runs(policy, (FREE, EARLY, ("status", "logs", "disk")), REPEATS[case])[0]
    script = EARLY if case in ("order-early", "grade-early") else FREE
    if case == "grade-guess":
        script = ("status", "logs")
    return grade(policy, script, REPORT if 65 in CASES[case] else None)[0]
