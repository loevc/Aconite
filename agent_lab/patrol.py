"""用虚拟时钟驱动磁盘巡检，模拟多个卷的定时回调。"""

from dataclasses import dataclass

from .disk_alarm import Alarm, Wake
from .runtime import Policies


@dataclass(frozen=True)
class Timer:
    volume: str
    generation: int
    wake: Wake


GENERATIONS = {"a": 4, "b": 2}
A = Timer("a", 4, Wake(14, "review"))
B = Timer("b", 2, Wake(13, "sample"))
OLD = Timer("a", 3, Wake(10, "sample"))
FRESH = Timer("a", 4, Wake(15, "sample"))
QUEUE = (A, OLD, B, FRESH, A)
TICKS = {"timer-early": 12, "timer-pair": 14, "timer-merge": 15}
CASES = {case: (210,) for case in TICKS}
CASES["timer-demo"] = ()


@dataclass(frozen=True)
class Step:
    alarm: Alarm
    failures: int
    wake: Wake
    event: str


RECOVERING = Alarm(True, 1, 12)
MISSES = {"miss-first": (RECOVERING, 0), "miss-second": (Alarm(True, 0, 12), 1),
          "miss-third": (Alarm(True, 0, 12), 2), "miss-long": (Alarm(), 50)}
CASES.update({case: (211,) for case in MISSES})


def failed(policy, alarm, failures, now):
    if policy.missed_sample is None:
        raise ValueError("需要 LAB-211")
    return policy.missed_sample(alarm, failures, now)


def describe(step):
    return (f"event={step.event} active={step.alarm.active} confirmations={step.alarm.confirmations} "
            f"last={step.alarm.last_sample} failures={step.failures} "
            f"next={step.wake.action}@{step.wake.minute}")


def due(policy, queue, generations, now):
    if policy.due_timers is None:
        raise ValueError("需要 LAB-210")
    return policy.due_timers(queue, generations.copy(), now)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in MISSES:
        return (describe(failed(policy, *MISSES[case], 15)),)
    if case == "timer-demo":
        return (f"current={GENERATIONS}", *(str(t) for t in QUEUE))
    ready = due(policy, QUEUE, GENERATIONS, TICKS[case])
    return tuple(f"{t.volume}/{t.generation} {t.wake.action}@{t.wake.minute}" for t in ready) or ("idle",)
