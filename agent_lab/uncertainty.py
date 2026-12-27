"""只在 storage 和 quota 两种解释间判断。所有概率均为虚构教学参数。"""

from dataclasses import dataclass
from fractions import Fraction

from .runtime import Policies


@dataclass(frozen=True)
class Sensor:
    name: str
    hit: Fraction
    false_alarm: Fraction


DISK = Sensor("disk", Fraction(4, 5), Fraction(1, 5))
CASES = {"belief-full": (90,), "belief-clear": (90,), "belief-rare": (90,)}


@dataclass(frozen=True)
class Loss:
    false_storage: int
    missed_storage: int
    review: int


DEFAULT = Loss(10, 10, 3)
LOSSES = {"risk-normal": DEFAULT, "risk-cautious": Loss(20, 10, 3),
          "risk-tie": Loss(15, 10, 3)}
CASES.update({case: (90, 91) for case in LOSSES})


def decision(policy, belief, loss):
    if policy.risk is None:
        raise ValueError("需要 LAB-91")
    action, cost = policy.risk(belief, loss)
    if action not in ("storage", "quota", "review") or not isinstance(cost, Fraction) or cost < 0:
        raise ValueError("无效的风险决策")
    return action, cost


def update(policy, prior, sensor, positive):
    if policy.posterior is None:
        raise ValueError("需要 LAB-90")
    value = policy.posterior(prior, sensor, positive)
    if not isinstance(value, Fraction) or not 0 <= value <= 1:
        raise ValueError("需要合法的后验概率分数")
    return value


def play(policy: Policies, case: str) -> tuple[str, ...]:
    prior = Fraction(1, 10) if case == "belief-rare" else Fraction(1, 2)
    positive = case != "belief-clear"
    belief = update(policy, prior, DISK, positive)
    trace = (f"prior={prior} disk_full={positive}", f"storage={belief} quota={1 - belief}")
    if case in LOSSES:
        action, cost = decision(policy, belief, LOSSES[case])
        trace += (f"action={action} loss={cost}",)
    return trace
