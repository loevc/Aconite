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
SWEEPS = {"race-one": COUNTS["weave-query"], "race-two": {"R": 2, "S": 2, "U": 1, "Q": 1},
          "race-block": COUNTS["weave-query"]}
CASES.update({case: (141, 142, 143, 144) for case in ("race-one", "race-two")})
CASES["race-block"] = (141, 142, 144)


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


@dataclass(frozen=True)
class RunResult:
    stale_cache: int | None
    stale_read: int | None
    valid_hit: bool


@dataclass(frozen=True)
class Summary:
    fixed: int
    dirty: int
    wrong: int
    lost: int
    witness: str | None


def sweep(policy, case):
    guard = policy.admit_write
    if case == "race-block":
        guard = reject_all
    if guard is None:
        raise ValueError("需要 LAB-143")
    if policy.race_summary is None:
        raise ValueError("需要 LAB-144")
    orders = schedules(policy, SWEEPS[case])

    def result(frames):
        cached, served = observe(policy, frames)
        return RunResult(cached, served, any(f.served == f.epoch for f in frames))

    rows = tuple((order, result(replay(order)), result(replay(order, guard))) for order in orders)
    stats = policy.race_summary(rows)
    if not isinstance(stats, Summary) or (stats.witness is not None and stats.witness not in orders):
        raise ValueError("需要 Summary 和可回放的反例")
    return (f"orders={len(rows)} fixed={stats.fixed} dirty={stats.dirty} wrong={stats.wrong} "
            f"lost={stats.lost} witness={stats.witness or '-'}",)


def reject_all(captured, epoch, cached):
    return False


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in SWEEPS:
        return sweep(policy, case)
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
