"""离线故障回放。时间是从同一原点起算的整数分钟。"""

from dataclasses import dataclass

from .runtime import Policies, run

CASES = {"as-known": (59,), "late-event": (59,),
         "before-retract": (59, 60), "after-retract": (59, 60),
         "split-status": (59, 60, 61), "settled-status": (59, 60, 61)}

LIVE = {"probe-fresh": 15, "probe-expired": 16, "probe-conflict": 14}
CASES.update({case: (59, 60, 61, 62) for case in LIVE})
REVIEWS = {"review-fresh": 15, "review-expired": 16, "review-conflict": 14}
CASES.update({case: (59, 60, 61, 62, 63) for case in REVIEWS})
LIVE.update(REVIEWS)


@dataclass(frozen=True)
class Retraction:
    target: str
    recorded: int


@dataclass(frozen=True)
class Record:
    key: str
    field: str
    value: str
    effective: int
    recorded: int


HISTORY = (
    Record("s1", "status", "running", 5, 6),
    Record("s2", "status", "stopped", 9, 12),
    Record("s3", "status", "running", 20, 8),
)


def subset(rows, keys):
    by_key = {r.key: r for r in rows}
    if not isinstance(keys, tuple) or any(type(k) is not str or k not in by_key for k in keys):
        raise ValueError("需要候选范围内的 ID 元组")
    if len(set(keys)) != len(keys):
        raise ValueError("重复 ID")
    return tuple(by_key[k] for k in keys)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if policy.asof is None:
        raise ValueError("需要 LAB-59")
    at, known = 10, 10 if case == "as-known" else 14
    history = HISTORY
    if 61 in CASES[case]:
        history += (Record("s4", "status", "running", 9, 13),)
    if case in ("after-retract", "settled-status"):
        known = 15
    if case in LIVE:
        at = known = LIVE[case]
    rows = subset(history, policy.asof(history, at, known))
    if any(r.effective > at or r.recorded > known for r in rows):
        raise ValueError("越过时间边界")
    trace = (f"at={at} known={known}", "visible=" + ",".join(r.key for r in rows))
    if 60 in CASES[case]:
        if policy.retract is None:
            raise ValueError("需要 LAB-60")
        notices = (Retraction("s2", 15),)
        rows = subset(rows, policy.retract(rows, notices, known))
        if any(n.target == r.key and n.recorded <= known for r in rows for n in notices):
            raise ValueError("引用了已撤回记录")
        trace += ("retained=" + ",".join(r.key for r in rows),)
    if 61 in CASES[case]:
        if policy.project is None:
            raise ValueError("需要 LAB-61")
        rows = subset(rows, policy.project(rows, "status"))
        if any(r.field != "status" for r in rows):
            raise ValueError("引用字段不符")
        values = {r.value for r in rows}
        state = next(iter(values)) if len(values) == 1 else "conflict" if values else "unknown"
        trace += ("sources=" + ",".join(r.key for r in rows), f"status={state}")
    if 62 in CASES[case]:
        if policy.refresh is None:
            raise ValueError("需要 LAB-62")
        refresh = policy.refresh(rows, at, 7)
        if type(refresh) is not bool:
            raise ValueError("复查决策必须是布尔值")
        first = "status" if refresh else "logs"
        result = run(policy, select=lambda _: first, limit=1)
        trace += (f"refresh={refresh}",)
        trace += tuple(f"live {event.tool}={event.value}" for event in result.events)
        trace += (result.result,)
        if 63 in CASES[case]:
            if policy.reconcile is None:
                raise ValueError("需要 LAB-63")
            verdict = policy.reconcile(rows, tuple(result.events))
            if verdict not in ("unchecked", "new", "same", "changed", "supported", "novel"):
                raise ValueError("无效核验结论")
            trace += (f"comparison={verdict}",)
    return trace
