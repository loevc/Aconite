"""固定逻辑毫秒上的诊断轨迹。时间包含等待，不能直接解释为 CPU 开销。"""

from dataclasses import dataclass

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


def play(policy: Policies, case: str) -> tuple[str, ...]:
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
