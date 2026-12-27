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


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "clock-demo":
        return (f"disk={OLD.value} remote_stamp={OLD.stamp} local_arrival={OLD.arrived}",
                *(f"local={p.sent} -> remote={p.remote} -> local={p.received}" for p in OLD.pings))
    if policy.sample_window is None:
        raise ValueError("需要 LAB-178")
    window = policy.sample_window(SINGLES[case])
    return ("invalid" if window is None else f"local=[{window[0]},{window[1]}]",)
