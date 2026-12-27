"""在单线程里枚举审核缓存的并发交错，每个字符推进一个原子步骤。"""

from dataclasses import dataclass
from math import comb

from .runtime import Policies


COUNTS = {"weave-two": {"R": 2, "U": 1}, "weave-query": {"R": 2, "U": 1, "Q": 1}}
CASES = {case: (141,) for case in COUNTS}
CASES["weave-demo"] = ()


@dataclass(frozen=True)
class Frame:
    action: str
    epoch: int
    cached: int | None
    served: int | None


def replay(order):
    epoch, pending, cached = 0, None, None
    frames = []
    for actor in order:
        served = None
        if actor == "R" and pending is None:
            pending = epoch
            action = "read"
        elif actor == "R":
            cached = pending
            pending = None
            action = "write"
        elif actor == "U":
            epoch += 1
            cached = None
            action = "invalidate"
        elif actor == "Q":
            served = cached
            action = "lookup"
        else:
            raise ValueError("未知角色")
        frames.append(Frame(action, epoch, cached, served))
    return tuple(frames)


def schedules(policy, counts):
    if policy.interleave is None:
        raise ValueError("需要 LAB-141")
    orders = policy.interleave(counts.copy())
    size, total = 1, 0
    for count in counts.values():
        total += count
        size *= comb(total, count)
    if (not isinstance(orders, tuple) or len(orders) != size or
            any(type(s) is not str or len(s) != total or any(s.count(k) != v for k, v in counts.items())
                for s in orders) or orders != tuple(sorted(set(orders)))):
        raise ValueError("请按字典序返回全部合法交错且不能重复")
    return orders


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "weave-demo":
        return tuple(f"{order} {f.action} epoch={f.epoch} cache={f.cached} served={f.served}"
                     for order in ("RRUQ", "RURQ") for f in replay(order))
    return schedules(policy, COUNTS[case])
