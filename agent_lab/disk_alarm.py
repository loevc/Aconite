"""离线告警策略。时间均为整数分钟，所有通知只写入演练轨迹。"""

from dataclasses import dataclass

from .disk_horizon import HORIZONS, Horizon, fit
from .runtime import Policies


@dataclass(frozen=True)
class Limits:
    urgent: int = 40
    clear: int = 60
    ttl: int = 5


LIMITS = Limits()
STEADY = Horizon(42, 98)
RISKS = {
    "risk-buffer": (STEADY, 12),
    "risk-possible": (STEADY, 14),
    "risk-certain": (Horizon(24, 35), 12),
    "risk-stale": (Horizon(24, 35), 18),
    "risk-static": (Horizon(None, None), 12),
    "risk-missing": (None, 12),
}
CASES = {case: (207,) for case in RISKS}
CASES["risk-demo"] = ()


@dataclass(frozen=True)
class Alarm:
    active: bool = False
    confirmations: int = 0
    last_sample: int | None = None


SAFE = Horizon(None, None)
SOON = Horizon(15, 30)
OPEN = (10, 10, SOON)
FIRST = (11, 11, SAFE)
SEQUENCES = {
    "alarm-repeat": (OPEN, (10, 11, SOON), FIRST, (11, 12, SAFE)),
    "alarm-close": (OPEN, FIRST, (12, 12, SAFE)),
    "alarm-gap": (OPEN, FIRST, (12, 12, None), (13, 13, SAFE)),
    "alarm-late": (OPEN, FIRST, (10, 12, SOON), (12, 13, SAFE)),
    "alarm-escalate": ((10, 10, Horizon(30, 42)), (10, 12, Horizon(30, 42))),
}
CASES.update({case: (207, 208) for case in SEQUENCES})


@dataclass(frozen=True)
class Wake:
    minute: int
    action: str


CHECKS = {
    "wake-crossing": ("full-steady", 12, Alarm()),
    "wake-watch": ("full-steady", 14, Alarm()),
    "wake-stale": ("full-steady", 18, Alarm()),
    "wake-confirm": ("full-static", 12, Alarm(True, 0, 11)),
    "wake-clear": ("full-static", 12, Alarm(True, 1, 11)),
    "wake-urgent": ("full-now", 12, Alarm()),
    "wake-spike": ("full-spike", 12, Alarm()),
}
CASES.update({case: (202, 204, 205, 206, 207, 208, 209) for case in CHECKS})


def schedule(policy, source, now, state):
    if policy.next_review is None:
        raise ValueError("需要 LAB-209")
    samples = HORIZONS[source]
    last = samples[-1]
    result = fit(policy, samples)
    if isinstance(result, str):
        span = None
        detail = result
    else:
        if policy.full_horizon is None:
            raise ValueError("需要 LAB-206")
        span = policy.full_horizon(last.capacity, *result)
        detail = f"forecast={span}"
    level = classify(policy, span, last.minute, now)
    updated, event = transition(policy, state, last.minute, level)
    wake = policy.next_review(span, last.minute, now, LIMITS, level, updated)
    if (wake.action not in ("sample", "review") or wake.minute < now
            or (wake.action == "review" and wake.minute == now)):
        raise ValueError("复查计划无法推进")
    return (detail, f"t={now} risk={level} event={event} active={updated.active}",
            f"next={wake.action} at={wake.minute}")


def transition(policy, state, sampled, level):
    if policy.advance_alarm is None:
        raise ValueError("需要 LAB-208")
    updated, event = policy.advance_alarm(state, sampled, level)
    if not isinstance(updated, Alarm) or event not in ("open", "resolve", "none"):
        raise ValueError("告警状态或事件无效")
    return updated, event


def replay(policy, sequence):
    state = Alarm()
    trace = []
    for sampled, now, span in sequence:
        level = classify(policy, span, sampled, now)
        state, event = transition(policy, state, sampled, level)
        trace.append(f"t={now} sample={sampled} {level} event={event} "
                     f"active={state.active} confirmations={state.confirmations}")
    return tuple(trace)


def classify(policy, span, sampled, now):
    if policy.disk_risk is None:
        raise ValueError("需要 LAB-207")
    level = policy.disk_risk(span, sampled, now, LIMITS)
    if level not in ("unknown", "urgent", "watch", "buffer", "clear"):
        raise ValueError("未知风险等级")
    return level


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in CHECKS:
        return schedule(policy, *CHECKS[case])
    if case in SEQUENCES:
        return replay(policy, SEQUENCES[case])
    if case == "risk-demo":
        return (f"sampled=12 horizon={STEADY}", str(LIMITS), "review at t=12,14,18")
    span, now = RISKS[case]
    return (f"t={now} risk={classify(policy, span, 12, now)}",)
