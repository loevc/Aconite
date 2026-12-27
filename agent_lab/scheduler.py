"""单个工作线程为多个工单提供只读检查，使用逻辑毫秒。"""

from dataclasses import dataclass

from .runtime import Policies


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


def play(policy: Policies, case: str) -> tuple[str, ...]:
    now = CLOCKS[case]
    ready = candidates(policy, JOBS, now)
    return (f"now={now}", "heads=" + ",".join(job.key for job in ready))
