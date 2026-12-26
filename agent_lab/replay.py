"""回放固定故障。用完整调用轨迹判断运行行为，避免依赖报告措辞。"""

from dataclasses import dataclass

from .runtime import Policies, run


@dataclass(frozen=True)
class Trace:
    attempts: tuple[str, ...]
    observations: tuple[str, ...]
    steps: int


@dataclass(frozen=True)
class Trial:
    name: str
    expected: Trace
    actual: Trace


TOOLS = ("status", "logs", "disk")
CASES = (
    ("normal", {}, Trace(TOOLS, TOOLS, 4)),
    ("timeout", {"logs": "timeout"}, Trace(("status", "logs", "logs", "disk"), TOOLS, 5)),
    ("denied", {"logs": "denied"}, Trace(("status", "logs"), ("status",), 2)),
)


def replay(policy: Policies) -> tuple[Trial, ...]:
    trials = []
    for name, failures, expected in CASES:
        state = run(policy, failures=failures)
        actual = Trace(tuple(state.attempts), tuple(e.tool for e in state.events), state.steps)
        trials.append(Trial(name, expected, actual))
    return tuple(trials)
