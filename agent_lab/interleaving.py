"""在单线程里枚举审核缓存的并发交错，每个字符推进一个原子步骤。"""

from dataclasses import dataclass
from math import comb

from .runtime import Policies


COUNTS = {"weave-two": {"R": 2, "U": 1}, "weave-query": {"R": 2, "U": 1, "Q": 1}}
CASES = {case: (141,) for case in COUNTS}
CASES["weave-demo"] = ()
WATCH = {"stale-hidden": "RUQR", "stale-seen": "RURQ", "stale-clean": "RRQU"}
CASES.update({case: (142,) for case in WATCH})
CASES["stale-scan"] = (141, 142)
GUARDS = {"guard-late": "RURQ", "guard-first": "RRQ", "guard-peer": "RUSSRQ",
          "guard-repeat": "RSSRQ"}
CASES.update({case: (143,) for case in GUARDS})


@dataclass(frozen=True)
class Frame:
    action: str
    epoch: int
    cached: int | None
    served: int | None


def replay(order, guard=None):
    epoch, pending, cached = 0, {}, None
    frames = []
    for actor in order:
        served = None
        if actor in ("R", "S") and actor not in pending:
            pending[actor] = epoch
            action = "read"
        elif actor in ("R", "S"):
            captured = pending.pop(actor)
            allowed = True if guard is None else guard(captured, epoch, cached)
            if type(allowed) is not bool:
                raise ValueError("回写策略必须返回布尔值")
            if allowed:
                cached = captured
            action = "write" if allowed else "skip"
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


def observe(policy, frames):
    if policy.stale_steps is None:
        raise ValueError("需要 LAB-142")
    found = policy.stale_steps(frames)
    if (not isinstance(found, tuple) or len(found) != 2 or
            any(i is not None and (type(i) is not int or not 1 <= i <= len(frames)) for i in found)):
        raise ValueError("需要两个从 1 开始的步骤编号或 None")
    return found


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in GUARDS:
        if policy.admit_write is None:
            raise ValueError("需要 LAB-143")
        order = GUARDS[case]
        frames = replay(order, policy.admit_write)
        return tuple(f"{actor} {f.action} cache={f.cached} served={f.served}"
                     for actor, f in zip(order, frames))
    if case in WATCH or case == "stale-scan":
        orders = (WATCH[case],) if case in WATCH else schedules(policy, COUNTS["weave-query"])
        lines = []
        for order in orders:
            cached, served = observe(policy, replay(order))
            lines.append(f"{order} stale_cache={cached} stale_read={served}")
        return tuple(lines)
    if case == "weave-demo":
        return tuple(f"{order} {f.action} epoch={f.epoch} cache={f.cached} served={f.served}"
                     for order in ("RRUQ", "RURQ") for f in replay(order))
    return schedules(policy, COUNTS[case])
