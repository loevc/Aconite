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
    return (f"prior={prior} disk_full={positive}", f"storage={belief} quota={1 - belief}")
