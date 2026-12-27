"""多卷巡检。每批只访问一个租户下的一台采集器。"""

from dataclasses import dataclass, replace

from .disk_alarm import Alarm, SAFE, SOON, STEADY, Wake
from .disk_horizon import Horizon
from .patrol import A, B, FRESH, OLD, RECOVERING, Timer, describe, due, evaluate, failed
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
TICKS = {
    "fleet-conflict": (15, "sample-clash"),
    "fleet-missing": (15, "sample-partial"),
    "fleet-timeout": (15, "timeout"),
    "fleet-cached": (14, "sample-reverse"),
}
CASES.update({case: tuple(range(207, 216)) for case in TICKS})


def match(policy, key, group, packets):
    if policy.match_samples is None:
        raise ValueError("需要 LAB-214")
    results = policy.match_samples(key, ROUTES[group[0].volume], group, packets)
    if tuple(results) != tuple(t.volume for t in group):
        raise ValueError("结果必须按原批次顺序覆盖每个卷")
    return results


def batches(policy, now, limit):
    timers = due(policy, QUEUE, GENERATIONS, now)
    return partition(policy, timers, limit)


def partition(policy, timers, limit):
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


def run_tick(policy, now, mode):
    if policy.fleet_tick is None:
        raise ValueError("需要 LAB-215")
    if policy.patrol_step is None:
        raise ValueError("需要 LAB-212")
    timers = due(policy, QUEUE, GENERATIONS, now)
    groups = partition(policy, timers, 2)
    pending = list(groups)
    trace = []
    steps = []

    def collect(group):
        if not pending or group != pending[0]:
            raise ValueError("未按计划读取批次")
        pending.pop(0)
        key = f"q{len(groups) - len(pending)}"
        trace.append(f"{key} volumes={','.join(t.volume for t in group)}")
        if key == "q1":
            if mode == "timeout":
                raise TimeoutError("east 超时")
            packets = PACKETS[mode]
        else:
            packets = tuple(Packet(key, ROUTES[t.volume], t.volume, t.generation, SAFE) for t in group)
        return match(policy, key, group, packets)

    def advance(timer, span):
        if pending or len(steps) >= len(timers) or timers[len(steps)] != timer:
            raise ValueError("必须在收齐批次后按原任务顺序推进")
        alarm = RECOVERING if timer.volume == "a" else Alarm(False, 0, 12)
        failures = 2 if timer.volume == "b" else 0
        step = policy.patrol_step(
            Wake(now, timer.wake.action), STEADY, alarm.last_sample, lambda: span,
            lambda value, at: evaluate(policy, alarm, value, at, now),
            lambda: failed(policy, alarm, failures, now))
        steps.append(step)
        return step

    results = policy.fleet_tick(timers, groups, collect, advance)
    if pending or len(steps) != len(timers) or results != tuple(steps):
        raise ValueError("巡检结果遗漏或顺序不符")
    return (*trace, *(f"{t.volume} {describe(s)}" for t, s in zip(timers, results)))


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in TICKS:
        return run_tick(policy, *TICKS[case])
    if case in PACKETS:
        results = match(policy, "q1", (B, FRESH), PACKETS[case])
        return tuple(f"{key}={span if span is not None else 'failed'}" for key, span in results.items())
    if case == "fleet-demo":
        return tuple(f"{t.volume}/{t.generation} {t.wake.action}@{t.wake.minute} "
                     f"{ROUTES[t.volume].tenant}/{ROUTES[t.volume].collector}" for t in QUEUE)
    groups = batches(policy, *LIMITS[case])
    return tuple(",".join(t.volume for t in group) for group in groups)
