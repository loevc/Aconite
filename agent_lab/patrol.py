"""用虚拟时钟驱动磁盘巡检，模拟多个卷的定时回调。"""

from dataclasses import dataclass

from .disk_alarm import Alarm, LIMITS, SAFE, SOON, STEADY, Wake, classify, transition
from .disk_horizon import Horizon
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
RUNS = {
    "patrol-open": (A, Alarm(False, 0, 12), (SOON,), 2),
    "patrol-recover": (FRESH, RECOVERING, (None, SAFE, SAFE), 3),
    "patrol-down": (FRESH, RECOVERING, (None, None, None, None), 4),
    "patrol-late": (Timer("a", 4, Wake(18, "review")), Alarm(False, 0, 12), (SAFE,), 2),
}
CASES.update({case: tuple(range(207, 213)) for case in RUNS})
CASES["patrol-demo"] = ()


def evaluate(policy, alarm, span, sampled, now):
    level = classify(policy, span, sampled, now)
    updated, event = transition(policy, alarm, sampled, level)
    if policy.next_review is None:
        raise ValueError("需要 LAB-209")
    wake = policy.next_review(span, sampled, now, LIMITS, level, updated)
    return Step(updated, 0, wake, event)


def replay(policy, timer, alarm, replies, rounds):
    if policy.patrol_step is None:
        raise ValueError("需要 LAB-212")
    trace = []
    failures = 0
    cached = STEADY
    remaining = list(replies)
    previous = OLD
    for _ in range(rounds):
        now = timer.wake.minute
        ready = due(policy, (previous, timer, timer), {"a": timer.generation}, now)
        if ready != (timer,):
            raise ValueError("本轮应只处理当前代次的一条记录")
        reads = []

        def sample():
            if reads or not remaining or timer.wake.action != "sample":
                raise ValueError("计划外采样")
            reads.append(remaining.pop(0))
            return reads[0]

        def assess(span, sampled):
            return evaluate(policy, alarm, span, sampled, now)

        def on_failure():
            return failed(policy, alarm, failures, now)

        step = policy.patrol_step(timer.wake, cached, alarm.last_sample, sample, assess, on_failure)
        if timer.wake.action == "sample" and not reads:
            raise ValueError("未执行采样")
        if reads and reads[0] is not None:
            cached = reads[0]
        if step.wake.minute < now or (step.wake.minute == now and
                                       (timer.wake.action, step.wake.action) != ("review", "sample")):
            raise ValueError("时钟无法推进")
        trace.append(f"t={now} {timer.wake.action} reads={len(reads)} {describe(step)}")
        alarm, failures = step.alarm, step.failures
        previous, timer = timer, Timer("a", timer.generation + 1, step.wake)
    return tuple(trace)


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
    if case == "patrol-demo":
        return (f"start={FRESH} alarm={RECOVERING}",
                "sample #1 unavailable", f"sample #2 {SAFE}", f"sample #3 {SAFE}")
    if case in RUNS:
        return replay(policy, *RUNS[case])
    if case in MISSES:
        return (describe(failed(policy, *MISSES[case], 15)),)
    if case == "timer-demo":
        return (f"current={GENERATIONS}", *(str(t) for t in QUEUE))
    ready = due(policy, QUEUE, GENERATIONS, TICKS[case])
    return tuple(f"{t.volume}/{t.generation} {t.wake.action}@{t.wake.minute}" for t in ready) or ("idle",)
