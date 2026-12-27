"""已登记的只读作业和按逻辑时间送达的工单撤销信号。"""

from dataclasses import dataclass

from .runtime import Policies, run
from .scheduler import JOBS, Job


@dataclass(frozen=True)
class Stop:
    ticket: str
    at: int


STOPS = (Stop("B", 5), Stop("A", 2), Stop("B", 4))
SNAPSHOTS = {"stop-before": 1, "stop-arrival": 2, "stop-deadline": 4}
CASES = {case: (121,) for case in SNAPSHOTS}
WRITES = {"write-during": 2, "write-gap": 5, "write-tie": 6, "write-after": 7}
CASES.update({case: (122,) for case in WRITES})


@dataclass(frozen=True)
class Delivery:
    job: Job
    start: int
    write: int


PLAN = (Delivery(JOBS[0], 0, 9), Delivery(JOBS[3], 4, 6),
        Delivery(JOBS[1], 6, 8), Delivery(JOBS[5], 8, 10))
REPLAYS = {"write-open": (), "write-stop": (Stop("A", 5), Stop("B", 10))}
CASES.update({case: (121, 122, 123) for case in REPLAYS})
CASES.update({"cost-snapshot": (124,), "cost-withdrawn": (121, 122, 123, 124)})


@dataclass(frozen=True)
class Cost:
    saved: int
    discarded: int
    published: int


def cost_line(policy, plan, attempts, keys):
    if policy.reconcile_cost is None:
        raise ValueError("需要 LAB-124")
    cost = policy.reconcile_cost(plan, attempts, keys)
    if not isinstance(cost, Cost):
        raise ValueError("需要 Cost 统计")
    values = (cost.saved, cost.discarded, cost.published)
    if any(type(v) is not int or v < 0 for v in values) or sum(values) != sum(d.job.cost for d in plan):
        raise ValueError("三类耗时之和应等于计划总耗时")
    return f"saved={cost.saved} discarded={cost.discarded} published={cost.published}"


def replay(policy, plan, stops):
    if policy.replay_writes is None:
        raise ValueError("需要 LAB-123")
    attempts, visible, decisions = [], {}, {}

    def cancelled(item):
        if item not in plan:
            raise ValueError("作业未登记")
        if item not in decisions:
            decisions[item] = bool(prune(policy, (item.job,), stops, item.start))
        return decisions[item]

    def invoke(item):
        if item not in plan or item.job.key in attempts:
            raise ValueError("只能执行已登记作业一次")
        if cancelled(item):
            raise ValueError("不能发起已撤销的调用")
        attempts.append(item.job.key)
        event = deliver(policy, item, stops)
        if event is not None:
            visible[item.job.key] = event
        return event

    keys = policy.replay_writes(plan, cancelled, invoke)
    if any(not cancelled(item) and item.job.key not in attempts for item in plan):
        raise ValueError("遗漏了未撤销的调用")
    if (not isinstance(keys, tuple) or any(type(k) is not str for k in keys)
            or set(keys) != set(visible) or len(keys) != len(visible)):
        raise ValueError("上下文必须恰好包含所有允许写入的结果")
    return tuple(attempts), {key: visible[key] for key in keys}


def deliver(policy: Policies, item: Delivery, stops: tuple[Stop, ...]):
    if policy.publish_result is None:
        raise ValueError("需要 LAB-122")
    state = run(Policies(), select=lambda _: item.job.tool, limit=1)
    if len(state.events) != 1:
        raise ValueError("需要一次成功的只读调用")
    decision = policy.publish_result(item, stops)
    if type(decision) is not bool:
        raise ValueError("写入决定必须是布尔值")
    return state.events[0] if decision else None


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
    if case == "cost-snapshot":
        return (cost_line(policy, PLAN, ("a1", "b2"), ("a1",)),)
    if case == "cost-withdrawn":
        attempts, context = replay(policy, PLAN, REPLAYS["write-stop"])
        return (cost_line(policy, PLAN, attempts, tuple(context)),)
    if case in REPLAYS:
        attempts, context = replay(policy, PLAN, REPLAYS[case])
        return ("calls=" + ",".join(attempts),) + tuple(
            f"{key} {event.tool}={event.value}" for key, event in context.items())
    if case in WRITES:
        item = Delivery(JOBS[0], 0, 6)
        at = WRITES[case]
        event = deliver(policy, item, (Stop("B", 1), Stop("A", at)))
        return (f"a1 finish=4 write=6 stop={at}", f"status={event.value}" if event else "discarded")
    now = SNAPSHOTS[case]
    dropped = prune(policy, JOBS, STOPS, now)
    return (f"now={now}", "cancelled=" + ",".join(dropped))
