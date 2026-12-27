"""用一条卷监测时间序列讨论有条件的容量预测。"""

from dataclasses import dataclass, replace

from .disk_followup import NOW
from .runtime import Policies


@dataclass(frozen=True)
class Sample:
    minute: int
    volume: str
    capacity: int
    percent: int
    reset: bool = False


LAST = Sample(12, NOW.volume, NOW.capacity, NOW.reading.percent)
GROWING = (replace(LAST, minute=10, percent=40), replace(LAST, minute=11, percent=41), LAST)
SERIES = {
    "tail-normal": GROWING,
    "tail-resize": (replace(GROWING[0], capacity=500), *GROWING[1:]),
    "tail-remount": (GROWING[0], replace(GROWING[1], volume="vol-b"), LAST),
    "tail-clean": (GROWING[0], replace(GROWING[1], reset=True), LAST),
    "tail-gap": (replace(GROWING[0], minute=8), *GROWING[1:]),
}
CASES = {case: (204,) for case in SERIES}
CASES["tail-demo"] = ()


def tail(policy, samples):
    if policy.stable_tail is None:
        raise ValueError("需要 LAB-204")
    return policy.stable_tail(samples, 2)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "tail-demo":
        return tuple(f"t={s.minute} {s.volume} {s.capacity} MiB {s.percent}% reset={s.reset}"
                     for s in SERIES["tail-clean"])
    rows = tail(policy, SERIES[case])
    return ("minutes=" + ",".join(str(s.minute) for s in rows),)
