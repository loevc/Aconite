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


def measure(policy, capacity, percent):
    if policy.used_range is None:
        raise ValueError("需要 LAB-202")
    return policy.used_range(capacity, percent)


def previous(policy, current, history):
    if policy.prior_disk is None:
        raise ValueError("需要 LAB-201")
    return policy.prior_disk(current, history)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in METERS:
        span = measure(policy, *METERS[case])
        return ("impossible" if span is None else f"used=[{span[0]},{span[1]}] MiB",)
    if case == "prior-demo":
        return ("同一挂载点，上次和这次的磁盘用量相差多少？",
                *(f"turn={s.reading.turn} {s.mount} {s.volume} {s.reading.percent}%"
                  for s in (OLDER, REPLACED, NOW)))
    prior = previous(policy, NOW, HISTORIES[case])
    return ("no baseline" if prior is None else f"turn={prior.reading.turn} {prior.reading.percent}%",)
