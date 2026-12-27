"""用一条卷监测时间序列讨论有条件的容量预测。"""

from dataclasses import dataclass, replace

from .disk_followup import NOW, measure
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


@dataclass(frozen=True)
class Band:
    minute: int
    low: int
    high: int


RATES = {
    "rate-steady": GROWING,
    "rate-level": tuple(replace(s, percent=42) for s in GROWING),
    "rate-spike": (GROWING[0], replace(GROWING[1], percent=60), LAST),
    "rate-short": SERIES["tail-clean"],
    "rate-exact": tuple(replace(s, capacity=100) for s in GROWING),
    "rate-invalid": tuple(replace(s, capacity=3) for s in GROWING),
}
CASES.update({case: (202, 204, 205) for case in RATES})


def fit(policy, samples):
    rows = tail(policy, samples)
    if len(rows) < 3:
        return "连续记录不足三条。"
    if policy.growth_rates is None:
        raise ValueError("需要 LAB-205")
    bands = []
    for row in rows:
        bounds = measure(policy, row.capacity, row.percent)
        if bounds is None:
            return "读数与容量不相容。"
        bands.append(Band(row.minute, *bounds))
    rates = policy.growth_rates(tuple(bands))
    if rates is None:
        return "没有能解释全部读数的非负整数恒定增速。"
    return tuple(bands), rates


def tail(policy, samples):
    if policy.stable_tail is None:
        raise ValueError("需要 LAB-204")
    return policy.stable_tail(samples, 2)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in RATES:
        result = fit(policy, RATES[case])
        if isinstance(result, str):
            return (result,)
        bands, rates = result
        return (*(f"t={b.minute} [{b.low},{b.high}] MiB" for b in bands),
                f"rate=[{rates[0]},{rates[1]}] MiB/min")
    if case == "tail-demo":
        return tuple(f"t={s.minute} {s.volume} {s.capacity} MiB {s.percent}% reset={s.reset}"
                     for s in SERIES["tail-clean"])
    rows = tail(policy, SERIES[case])
    return ("minutes=" + ",".join(str(s.minute) for s in rows),)
