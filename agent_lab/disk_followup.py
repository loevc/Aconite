"""磁盘问答的后续回合。挂载点可能换卷，同一卷也可能扩容。"""

from dataclasses import dataclass, replace

from .capstone import Evidence, PRIOR, READING
from .runtime import Policies


@dataclass(frozen=True)
class Snapshot:
    session: str
    mount: str
    volume: str
    capacity: int
    reading: Evidence
    delivered: bool = True


BEFORE = Snapshot("s1", "/data", "vol-a", 1000, PRIOR)
NOW = replace(BEFORE, reading=READING)
OLDER = replace(BEFORE, reading=replace(PRIOR, turn=1, percent=75))
OTHER = replace(BEFORE, session="s2", reading=replace(PRIOR, percent=5))
REPLACED = replace(BEFORE, volume="vol-b")
HISTORIES = {
    "prior-normal": (BEFORE, OTHER, OLDER, NOW, BEFORE),
    "prior-draft": (OLDER, replace(BEFORE, delivered=False)),
    "prior-remount": (OLDER, REPLACED),
    "prior-conflict": (BEFORE, replace(BEFORE, capacity=2000)),
}
CASES = {case: (201,) for case in HISTORIES}
CASES["prior-demo"] = ()
METERS = {
    "meter-current": (1000, 42),
    "meter-full": (1000, 100),
    "meter-empty": (1000, 0),
    "meter-small": (3, 42),
    "meter-exact": (100, 42),
}
CASES.update({case: (202,) for case in METERS})


@dataclass(frozen=True)
class Change:
    direction: str
    low: int
    high: int


COMPARISONS = {
    "usage-drop": (NOW, (BEFORE,)),
    "usage-grow": (replace(NOW, capacity=3000), (BEFORE,)),
    "usage-overlap": (replace(NOW, capacity=2400), (BEFORE,)),
    "usage-replaced": (NOW, HISTORIES["prior-remount"]),
    "usage-invalid": (replace(NOW, capacity=3), (BEFORE,)),
    "usage-flat": (replace(NOW, capacity=100),
                   (replace(BEFORE, capacity=100, reading=replace(PRIOR, percent=42)),)),
}
CASES.update({case: (201, 202, 203) for case in COMPARISONS})
CASES["usage-demo"] = ()
LABELS = {"up": "增加", "down": "减少", "flat": "不变", "uncertain": "方向无法确定"}


def source(item):
    r = item.reading
    return f"第 {r.turn} 轮 {r.tool}/{r.call}，容量 {item.capacity} MiB，显示 {r.percent}%"


def compare(policy, current, history):
    prior = previous(policy, current, history)
    if prior is None:
        return ("找不到可比较的上次读数，请确认卷和回合。",)
    if policy.usage_change is None:
        raise ValueError("需要 LAB-203")
    spans = [measure(policy, s.capacity, s.reading.percent) for s in (prior, current)]
    if None in spans:
        return ("容量与读数不相容，需要复查计量记录。",)
    result = policy.usage_change(*spans)
    if result.direction not in LABELS or result.low > result.high:
        raise ValueError("无效的变化结论")
    return (f"{current.reading.ticket} {current.mount} 卷 {current.volume}",
            source(prior), source(current),
            f"已用空间{LABELS[result.direction]}。本次减上次为 [{result.low},{result.high}] MiB。")


def measure(policy, capacity, percent):
    if policy.used_range is None:
        raise ValueError("需要 LAB-202")
    return policy.used_range(capacity, percent)


def previous(policy, current, history):
    if policy.prior_disk is None:
        raise ValueError("需要 LAB-201")
    return policy.prior_disk(current, history)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "usage-demo":
        return ("比上次少用了多少空间？", source(BEFORE),
                *(f"{key} {source(COMPARISONS[key][0])}"
                  for key in ("usage-drop", "usage-overlap", "usage-grow")))
    if case in COMPARISONS:
        return compare(policy, *COMPARISONS[case])
    if case in METERS:
        span = measure(policy, *METERS[case])
        return ("impossible" if span is None else f"used=[{span[0]},{span[1]}] MiB",)
    if case == "prior-demo":
        return ("同一挂载点，上次和这次的磁盘用量相差多少？",
                *(f"turn={s.reading.turn} {s.mount} {s.volume} {s.reading.percent}%"
                  for s in (OLDER, REPLACED, NOW)))
    prior = previous(policy, NOW, HISTORIES[case])
    return ("no baseline" if prior is None else f"turn={prior.reading.turn} {prior.reading.percent}%",)
