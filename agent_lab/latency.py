"""固定逻辑毫秒上的诊断轨迹。时间包含等待，不能直接解释为 CPU 开销。"""

from dataclasses import dataclass, replace

from .runtime import Policies


@dataclass(frozen=True)
class Span:
    key: str
    parent: str | None
    start: int
    end: int


TRACE = (
    Span("agent", None, 0, 30),
    Span("plan", "agent", 1, 6),
    Span("tools", "agent", 7, 23),
    Span("logs", "tools", 8, 19),
    Span("disk", "tools", 12, 22),
    Span("report", "agent", 23, 29),
)
TARGETS = {"time-agent": "agent", "time-tools": "tools", "time-leaf": "disk"}
CASES = {name: (113,) for name in TARGETS}
LOADS = {"load-agent": "agent", "load-tools": "tools", "load-leaf": "disk"}
CASES.update({name: (113, 114) for name in LOADS})


@dataclass(frozen=True)
class Task:
    key: str
    ms: int
    needs: tuple[str, ...] = ()


FLOW = (
    Task("plan", 5),
    Task("log-wait", 2, ("plan",)),
    Task("logs", 11, ("log-wait",)),
    Task("disk-wait", 6, ("plan",)),
    Task("disk", 10, ("disk-wait",)),
    Task("report", 6, ("logs", "disk")),
)
WAITS = {"path-disk": 6, "path-tie": 3, "path-logs": 1}
CASES.update({name: (115,) for name in WAITS})
OPTIONS = (("logs", 2), ("disk-wait", 2), ("report", 3))
SAVINGS = {"logs": 4, "disk-wait": 5, "report": 2}
BUDGETS = {"tune-two": 2, "tune-four": 4, "tune-five": 5}
CASES.update({name: (115, 116) for name in BUDGETS})


def tune(policy, budget):
    if policy.optimize is None:
        raise ValueError("需要 LAB-116")
    prices = dict(OPTIONS)
    tested = {}

    def measure(keys):
        if (not isinstance(keys, tuple) or any(type(k) is not str or k not in prices for k in keys)
                or keys != tuple(k for k in prices if k in keys)
                or sum(prices[k] for k in keys) > budget):
            raise ValueError("无效或超预算的优化组合")
        if keys not in tested:
            tasks = tuple(replace(t, ms=t.ms - SAVINGS[t.key]) if t.key in keys else t for t in FLOW)
            tested[keys] = critical_path(policy, tasks)
        return tested[keys][1]

    before = measure(())
    selected = policy.optimize(OPTIONS, budget, measure)
    after = measure(selected)
    path = tested[selected][0]
    return (f"budget={budget} selected={selected}", f"before_ms={before} after_ms={after}",
            "path=" + " → ".join(path))


def critical_path(policy, tasks):
    if policy.critical is None:
        raise ValueError("需要 LAB-115")
    path = policy.critical(tasks, "report")
    lookup = {task.key: task for task in tasks}
    if (not isinstance(path, tuple) or not path or path[-1] != "report"
            or any(type(k) is not str or k not in lookup for k in path)):
        raise ValueError("无效的关键路径")
    if lookup[path[0]].needs or any(a not in lookup[b].needs for a, b in zip(path, path[1:])):
        raise ValueError("路径依赖不连续")
    return path, sum(lookup[k].ms for k in path)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in BUDGETS:
        return tune(policy, BUDGETS[case])
    if case in WAITS:
        tasks = tuple(replace(t, ms=WAITS[case]) if t.key == "disk-wait" else t for t in FLOW)
        path, duration = critical_path(policy, tasks)
        return ("path=" + " → ".join(path), f"finish_ms={duration}")
    if policy.exclusive is None:
        raise ValueError("需要 LAB-113")
    key = LOADS[case] if case in LOADS else TARGETS[case]
    span = next(s for s in TRACE if s.key == key)
    total = span.end - span.start
    own = policy.exclusive(TRACE, key)
    if type(own) is not int or not 0 <= own <= total:
        raise ValueError("自身耗时超出调用区间")
    trace = (f"span={key} total_ms={total}", f"exclusive_ms={own}")
    if case in LOADS:
        if policy.concurrency is None:
            raise ValueError("需要 LAB-114")
        children = tuple(s for s in TRACE if s.parent == key)
        bins = policy.concurrency(span, children)
        if (not isinstance(bins, dict) or any(type(k) is not int or not 0 <= k <= len(children)
                                              or type(v) is not int or v <= 0 for k, v in bins.items())):
            raise ValueError("并发统计格式无效")
        if sum(bins.values()) != total or bins.get(0, 0) != own:
            raise ValueError("墙钟时间不一致")
        work = sum(s.end - s.start for s in children)
        if sum(k * v for k, v in bins.items()) != work:
            raise ValueError("子调用累计时间不一致")
        trace += (f"load_ms={dict(sorted(bins.items()))}", f"child_ms={work}")
    return trace
