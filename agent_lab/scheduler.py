"""单个工作线程为多个工单提供只读检查，使用逻辑毫秒。"""

from dataclasses import dataclass

from .runtime import Policies, run


@dataclass(frozen=True)
class Job:
    key: str
    ticket: str
    tool: str
    arrival: int
    deadline: int
    cost: int


JOBS = (
    Job("a1", "A", "status", 0, 10, 4),
    Job("a2", "A", "logs", 0, 14, 2),
    Job("b1", "B", "status", 1, 4, 1),
    Job("b2", "B", "disk", 2, 12, 2),
    Job("a3", "A", "disk", 2, 16, 1),
    Job("b3", "B", "logs", 5, 13, 2),
)
CLOCKS = {"queue-start": 0, "queue-wait": 3, "queue-expire": 4}
CASES = {case: (117,) for case in CLOCKS}
SHARES = {"fair-even": {}, "fair-weight": {"A": 3}, "fair-tie": {"A": 2}}
CASES.update({case: (117, 118) for case in SHARES})
RUNS = {"worker-even": (JOBS, None), "worker-timeout": (JOBS, "b2"),
        "worker-idle": (JOBS[-1:], None)}
CASES.update({case: (117, 118, 119) for case in RUNS})
CASES.update({"queue-report": (120,), "worker-report": (117, 118, 119, 120)})


@dataclass(frozen=True)
class Outcome:
    job: Job
    start: int | None
    ok: bool


def candidates(policy, jobs, now):
    if policy.heads is None:
        raise ValueError("需要 LAB-117")
    keys = policy.heads(jobs, now)
    index = {job.key: job for job in jobs}
    if not isinstance(keys, tuple) or any(type(k) is not str or k not in index for k in keys):
        raise ValueError("无效的队首编号")
    selected = tuple(index[k] for k in keys)
    if len({job.ticket for job in selected}) != len(selected):
        raise ValueError("每个工单只能有一个队首")
    if any(not job.arrival <= now < job.deadline for job in selected):
        raise ValueError("作业未到达或已过期")
    return selected


def fair_pick(policy, ready, used, weights):
    if policy.fair is None:
        raise ValueError("需要 LAB-118")
    key = policy.fair(ready, used.copy(), weights.copy())
    if not ready and key is None:
        return None
    for job in ready:
        if job.key == key:
            return job
    raise ValueError("必须选择一个就绪队首")


def simulate(policy, jobs, timeout):
    if policy.tick is None:
        raise ValueError("需要 LAB-119")
    now, used = 0, {}
    outcomes, lines = [], []
    while jobs:
        for job in jobs:
            if job.deadline <= now:
                outcomes.append(Outcome(job, None, False))
                lines.append(f"{job.key} expired")
        jobs = tuple(job for job in jobs if job.deadline > now)
        if not jobs:
            break
        chosen = fair_pick(policy, candidates(policy, jobs, now), used, {})
        if chosen is None:
            if any(j.arrival <= now for j in jobs):
                raise ValueError("有就绪作业时不能空转")
            label = "idle"
        else:
            failures = {chosen.tool: "timeout"} if chosen.key == timeout else {}
            state = run(Policies(), select=lambda _: chosen.tool, limit=1, failures=failures)
            if state.attempts != [chosen.tool]:
                raise ValueError("未执行指定工具")
            outcomes.append(Outcome(chosen, now, not state.failed))
            label = chosen.key + (" timeout" if state.failed else " ok")
            jobs = tuple(j for j in jobs if j != chosen)
        end, used = policy.tick(now, used.copy(), chosen, jobs)
        if type(end) is not int or end <= now or not isinstance(used, dict):
            raise ValueError("需要推进时钟并返回服务量字典")
        if chosen is None and end != min(j.arrival for j in jobs):
            raise ValueError("空闲时应跳到下一次到达")
        lines.append(f"{now}->{end} {label}")
        now = end
    return tuple(lines), tuple(outcomes)


@dataclass(frozen=True)
class Totals:
    started: int
    failed: int
    expired: int
    wait_ms: int


def report(policy, outcomes):
    if policy.queue_stats is None:
        raise ValueError("需要 LAB-120")
    totals = policy.queue_stats(outcomes)
    if not isinstance(totals, dict) or set(totals) != {item.job.ticket for item in outcomes}:
        raise ValueError("每张工单都需要统计")
    if not all(isinstance(row, Totals) for row in totals.values()):
        raise ValueError("统计值必须为 Totals")
    return tuple(f"{ticket} started={row.started} failed={row.failed} "
                 f"expired={row.expired} wait_ms={row.wait_ms}"
                 for ticket, row in sorted(totals.items()))


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "queue-report":
        return report(policy, (Outcome(JOBS[0], 0, True), Outcome(JOBS[2], None, False)))
    if case == "worker-report":
        lines, outcomes = simulate(policy, *RUNS["worker-timeout"])
        return lines + report(policy, outcomes)
    if case in RUNS:
        return simulate(policy, *RUNS[case])[0]
    if case in SHARES:
        ready = candidates(policy, JOBS, 3)
        job = fair_pick(policy, ready, {"A": 4, "B": 2}, SHARES[case])
        return ("now=3 used=A:4,B:2", f"pick={job.key if job else 'idle'}")
    now = CLOCKS[case]
    ready = candidates(policy, JOBS, now)
    return (f"now={now}", "heads=" + ",".join(job.key for job in ready))
