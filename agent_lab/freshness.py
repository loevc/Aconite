"""模拟多个独立采集器上报同一主机磁盘用量。时间单位为毫秒。"""

from dataclasses import dataclass

from .runtime import Policies, SAMPLES


@dataclass(frozen=True)
class Ping:
    sent: int
    remote: int
    received: int


@dataclass(frozen=True)
class Sample:
    source: str
    value: str
    stamp: int
    arrived: int
    pings: tuple[Ping, ...]


P1 = Ping(80, 180, 90)
P2 = Ping(91, 189, 95)
OLD = Sample("cache", SAMPLES["disk"], 190, 110, (P1, P2))
SINGLES = {
    "clock-wide": Sample("cache", OLD.value, 190, 110, (P1,)),
    "clock-tight": OLD,
    "clock-cap": Sample("cache", OLD.value, 190, 94, (P1,)),
    "clock-jump": Sample("cache", OLD.value, 190, 110, (P1, Ping(91, 220, 95))),
}
CASES = {case: (178,) for case in SINGLES}
CASES["clock-demo"] = ()


@dataclass(frozen=True)
class Observation:
    source: str
    value: str
    earliest: int
    latest: int


LIVE = Sample("probe", "40%", 50, 105, (Ping(90, 40, 93),))
EDGE = Sample("probe", "40%", 46, 105, LIVE.pings)
AGREE = Sample("probe", OLD.value, 46, 105, LIVE.pings)
GROUPS = {
    "newest-late": (LIVE, OLD),
    "newest-tie": (EDGE, OLD),
    "newest-agree": (AGREE, OLD),
    "newest-invalid": (LIVE, SINGLES["clock-jump"]),
}
CASES.update({case: (178, 179) for case in GROUPS})


def candidates(policy, samples):
    if policy.latest_samples is None:
        raise ValueError("需要 LAB-179")
    observations = []
    for sample in samples:
        bounds = policy.sample_window(sample)
        if bounds is None:
            return None
        observations.append(Observation(sample.source, sample.value, *bounds))
    return policy.latest_samples(tuple(observations))


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "clock-demo":
        return (f"disk={OLD.value} remote_stamp={OLD.stamp} local_arrival={OLD.arrived}",
                *(f"local={p.sent} -> remote={p.remote} -> local={p.received}" for p in OLD.pings))
    if policy.sample_window is None:
        raise ValueError("需要 LAB-178")
    if case in GROUPS:
        rows = candidates(policy, GROUPS[case])
        if rows is None:
            return ("invalid",)
        return tuple(f"{r.source}={r.value} [{r.earliest},{r.latest}]" for r in rows)
    window = policy.sample_window(SINGLES[case])
    return ("invalid" if window is None else f"local=[{window[0]},{window[1]}]",)
