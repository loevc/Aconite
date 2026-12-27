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


@dataclass(frozen=True)
class Horizon:
    earliest: int | None
    latest: int | None


HORIZONS = {
    "full-steady": GROWING,
    "full-level": RATES["rate-level"],
    "full-exact": RATES["rate-exact"],
    "full-static": tuple(replace(s, capacity=100) for s in RATES["rate-level"]),
    "full-rounded": tuple(replace(s, percent=100) for s in GROWING),
    "full-now": tuple(replace(s, capacity=100, percent=100) for s in GROWING),
    "full-spike": RATES["rate-spike"],
}
CASES.update({case: (202, 204, 205, 206) for case in HORIZONS})
CASES["full-demo"] = ()


def project(policy, samples):
    result = fit(policy, samples)
    if isinstance(result, str):
        return (result, "无法估算写满时间。")
    if policy.full_horizon is None:
        raise ValueError("需要 LAB-206")
    bands, rates = result
    last = samples[-1]
    span = policy.full_horizon(last.capacity, bands, rates)
    if span.earliest is None and span.latest is None:
        answer = "按此假设，磁盘不会写满。"
    elif span.earliest is None or span.earliest < 0:
        raise ValueError("最早时间无效")
    elif span.latest is None:
        first = "末次采样时可能已满" if span.earliest == 0 else f"最早可能在 {span.earliest} 分钟后写满"
        answer = first + "，无法给出有限的最晚时间。"
    elif span.latest < span.earliest:
        raise ValueError("最晚时间早于最早时间")
    elif span.latest == 0:
        answer = "最后一次采样时已满。"
    elif span.earliest == span.latest:
        answer = f"末次采样后 {span.latest} 分钟写满。"
    else:
        answer = f"写满时间在末次采样后第 {span.earliest} 至第 {span.latest} 分钟之间。"
    return (f"卷 {last.volume}，采样 t={bands[0].minute}–{last.minute}，容量 {last.capacity} MiB。",
            f"假设容量不变，继续以恒定速度增长（{rates[0]}–{rates[1]} MiB/分钟）。",
            answer)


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
    if case == "full-demo":
        return ("同样连续三次显示 42%，还能用多久？",
                *(f"{name} capacity={HORIZONS[name][0].capacity} MiB "
                  + " ".join(f"t={s.minute}:{s.percent}%" for s in HORIZONS[name])
                  for name in ("full-static", "full-level")))
    if case in HORIZONS:
        return project(policy, HORIZONS[case])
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
