"""已登记的只读作业和按逻辑时间送达的工单撤销信号。"""

from dataclasses import dataclass

from .runtime import Policies
from .scheduler import JOBS, Job


@dataclass(frozen=True)
class Stop:
    ticket: str
    at: int


STOPS = (Stop("B", 5), Stop("A", 2), Stop("B", 4))
SNAPSHOTS = {"stop-before": 1, "stop-arrival": 2, "stop-deadline": 4}
CASES = {case: (121,) for case in SNAPSHOTS}


def prune(policy: Policies, pending: tuple[Job, ...], stops: tuple[Stop, ...], now: int):
    if policy.prune_queue is None:
        raise ValueError("需要 LAB-121")
    dropped = policy.prune_queue(pending, stops, now)
    keys = {job.key for job in pending}
    if (not isinstance(dropped, tuple) or any(type(k) is not str or k not in keys for k in dropped)
            or len(set(dropped)) != len(dropped)):
        raise ValueError("撤销列表应为无重复的待执行作业编号元组")
    return dropped


def play(policy: Policies, case: str) -> tuple[str, ...]:
    now = SNAPSHOTS[case]
    dropped = prune(policy, JOBS, STOPS, now)
    return (f"now={now}", "cancelled=" + ",".join(dropped))
