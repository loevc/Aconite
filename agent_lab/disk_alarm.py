"""离线告警策略。时间均为整数分钟，所有通知只写入演练轨迹。"""

from dataclasses import dataclass

from .disk_horizon import Horizon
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


def classify(policy, span, sampled, now):
    if policy.disk_risk is None:
        raise ValueError("需要 LAB-207")
    level = policy.disk_risk(span, sampled, now, LIMITS)
    if level not in ("unknown", "urgent", "watch", "buffer", "clear"):
        raise ValueError("未知风险等级")
    return level


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "risk-demo":
        return (f"sampled=12 horizon={STEADY}", str(LIMITS), "review at t=12,14,18")
    span, now = RISKS[case]
    return (f"t={now} risk={classify(policy, span, 12, now)}",)
