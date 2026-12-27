"""多卷巡检。每批只访问一个租户下的一台采集器。"""

from dataclasses import dataclass, replace

from .disk_alarm import SAFE, SOON, Wake
from .disk_horizon import Horizon
from .patrol import A, B, FRESH, OLD, Timer, due
from .runtime import Policies


@dataclass(frozen=True)
class Endpoint:
    tenant: str
    collector: str


PRIMARY = Endpoint("ops", "east")
ROUTES = {"a": PRIMARY, "b": PRIMARY, "c": Endpoint("billing", "east"),
          "d": Endpoint("ops", "west"), "e": PRIMARY}
C = Timer("c", 1, Wake(13, "sample"))
D = Timer("d", 1, Wake(14, "sample"))
E = Timer("e", 1, Wake(16, "sample"))
QUEUE = (E, FRESH, C, A, D, OLD, B, B)
GENERATIONS = {"a": 4, "b": 2, "c": 1, "d": 1, "e": 1}
LIMITS = {"fleet-review": (14, 2), "fleet-pair": (15, 2),
          "fleet-split": (16, 2), "fleet-wide": (16, 3)}
CASES = {case: (210, 213) for case in LIMITS}
CASES["fleet-demo"] = ()

Batches = tuple[tuple[Timer, ...], ...]


@dataclass(frozen=True)
class Packet:
    batch: str
    endpoint: Endpoint
    volume: str
    generation: int
    span: Horizon | None


ACK_A = Packet("q1", PRIMARY, "a", 4, SAFE)
ACK_B = Packet("q1", PRIMARY, "b", 2, SOON)
PACKETS = {
    "sample-reverse": (ACK_A, ACK_B, ACK_A),
    "sample-partial": (ACK_B, replace(ACK_A, batch="q0"), replace(ACK_A, generation=3)),
    "sample-clash": (ACK_A, ACK_B, replace(ACK_B, span=None), ACK_B),
    "sample-foreign": (replace(ACK_A, endpoint=ROUTES["c"]), replace(ACK_B, volume="e")),
}
CASES.update({case: (214,) for case in PACKETS})


def match(policy, key, group, packets):
    if policy.match_samples is None:
        raise ValueError("需要 LAB-214")
    results = policy.match_samples(key, ROUTES[group[0].volume], group, packets)
    if tuple(results) != tuple(t.volume for t in group):
        raise ValueError("结果必须按原批次顺序覆盖每个卷")
    return results


def batches(policy, now, limit):
    timers = due(policy, QUEUE, GENERATIONS, now)
    if policy.collector_batches is None:
        raise ValueError("需要 LAB-213")
    groups = policy.collector_batches(timers, ROUTES.copy(), limit)
    expected = [t for t in timers if t.wake.action == "sample"]
    actual = [t for group in groups for t in group]
    if len(actual) != len(expected) or set(actual) != set(expected):
        raise ValueError("采样任务缺失、重复或意外增加")
    for group in groups:
        if not group or len(group) > limit or len({ROUTES[t.volume] for t in group}) != 1:
            raise ValueError("空批、超限或采集范围混用")
    return groups


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in PACKETS:
        results = match(policy, "q1", (B, FRESH), PACKETS[case])
        return tuple(f"{key}={span if span is not None else 'failed'}" for key, span in results.items())
    if case == "fleet-demo":
        return tuple(f"{t.volume}/{t.generation} {t.wake.action}@{t.wake.minute} "
                     f"{ROUTES[t.volume].tenant}/{ROUTES[t.volume].collector}" for t in QUEUE)
    groups = batches(policy, *LIMITS[case])
    return tuple(",".join(t.volume for t in group) for group in groups)
