"""按逻辑秒回放跨任务的工具故障。所有调用都使用本地样本。"""

from dataclasses import dataclass

from .evaluation import REPORT, REQUIRED
from .runtime import Policies, run

CASES = {"trip-logs": (68,), "trip-disk": (68,),
         "half-race": (68, 69), "half-expiry": (68, 69)}
FAULTS = {"heal-ok": "A", "heal-fail": "C"}
CASES.update({name: (68, 69, 70) for name in FAULTS})
FALLBACKS = {"fallback-healed": "A", "fallback-disk": "C", "fallback-none": "C"}
FAULTS.update(FALLBACKS)
CASES.update({name: (65, 68, 69, 70, 71) for name in FALLBACKS})


@dataclass(frozen=True)
class Circuit:
    until: int | None = None
    probe: str | None = None
    expires: int | None = None


@dataclass(frozen=True)
class Sample:
    tool: str
    at: int
    outcome: str


def history() -> tuple[Sample, ...]:
    rows = []
    for at, tool, fault in ((5, "logs", ""), (6, "logs", "timeout"),
                            (7, "disk", "timeout"), (8, "logs", ""),
                            (9, "logs", "denied"), (10, "logs", "timeout")):
        result = run(Policies(), select=lambda _: tool, limit=1,
                     guard=lambda *_: fault != "denied", failures={tool: fault})
        rows.append(Sample(tool, at, result.audit[-1].phase))
    return tuple(rows)


def diagnose(policy: Policies, state: Circuit, case: str) -> tuple[str, ...]:
    if policy.fallback is None or policy.grounding is None:
        raise ValueError("需要 LAB-71 和 LAB-65")
    allowed = REQUIRED - {"disk"} if case == "fallback-none" else REQUIRED
    blocked = frozenset() if policy.admit(state, 17) == "call" else frozenset({"logs"})
    preferred = ("logs", "disk", "status")

    def select(events):
        if not events:
            return "status"
        used = frozenset(e.tool for e in events)
        choice = policy.fallback(preferred, allowed, blocked, used)
        if choice is not None and (type(choice) is not str or choice not in preferred
                                   or choice not in allowed - blocked - used):
            raise ValueError("降级工具不可用")
        return choice

    result = run(Policies(), select=select, limit=3,
                 guard=lambda tool, _: tool in allowed and tool not in blocked)
    missing = policy.grounding(tuple(result.events), REPORT.copy(), REQUIRED)
    if not isinstance(missing, tuple) or any(type(k) is not str or k not in REQUIRED for k in missing):
        raise ValueError("需要未获支持的字段元组")
    return ("live=" + ",".join(result.attempts), f"unsupported={missing}")


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if policy.trip is None:
        raise ValueError("需要 LAB-68")
    tool = "disk" if case == "trip-disk" else "logs"
    samples = history()
    opened = policy.trip(samples, tool, 10, 5, 3)
    if type(opened) is not bool:
        raise ValueError("熔断决策必须为布尔值")
    trace = tuple(f"{s.at} {s.tool} {s.outcome}" for s in samples)
    trace += (f"{tool} open={opened}",)
    if 69 not in CASES[case]:
        return trace
    if policy.admit is None:
        raise ValueError("需要 LAB-69")
    state = Circuit(13) if opened else Circuit()
    requests = ((12, "early"), (13, "A"), (13, "B"))
    pending = []
    if case == "half-expiry" or case in FAULTS:
        requests += ((15, "C"),)
    for now, key in requests:
        action = policy.admit(state, now)
        if action not in ("call", "block", "probe"):
            raise ValueError("无效准入动作")
        if action == "probe":
            state = Circuit(state.until, key, now + 2)
            if case in FAULTS:
                faults = {tool: "timeout"} if key == FAULTS[case] else {}
                result = run(Policies(), select=lambda _: tool, failures=faults, limit=1)
                pending.append((key, bool(result.events)))
        trace += (f"{now} {key} {action}",)
    if case in FAULTS:
        if policy.settle is None:
            raise ValueError("需要 LAB-70")
        for key, ok in pending:
            state = policy.settle(state, key, ok, 16, 3)
            if not isinstance(state, Circuit):
                raise ValueError("需要熔断器快照")
            trace += (f"16 {key} ok={ok} until={state.until} probe={state.probe}",)
    if case in FALLBACKS:
        trace += diagnose(policy, state, case)
    return trace
