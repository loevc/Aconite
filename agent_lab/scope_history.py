"""用户改口后的诊断证据。每轮给出用户明确允许的完整只读范围。"""

from dataclasses import dataclass

from .clarify import OPTIONS, Option
from .runtime import Policies


STATUS = Option("api", "status")
LOG = Option("api", "logs")
WORKER = Option("worker", "logs")
FULL = frozenset((STATUS, LOG))
LIMITED = frozenset((STATUS,))
Turns = tuple[frozenset[Option], ...]
HISTORIES = {
    "grant-stable": (FULL, FULL, FULL),
    "grant-narrow": (FULL, LIMITED),
    "grant-back": (FULL, LIMITED, FULL),
    "grant-switch": (FULL, frozenset((WORKER,))),
    "grant-stop": (FULL, frozenset()),
}
CASES = {name: (231,) for name in HISTORIES}
CASES["grant-demo"] = ()


@dataclass(frozen=True)
class Note:
    key: str
    turn: int
    source: Option | None = None
    parents: tuple[str, ...] = ()


NOTES = (
    Note("answer", 3, parents=("summary", "health")),
    Note("summary", 1, parents=("raw", "health")),
    Note("raw", 1, LOG),
    Note("health", 1, STATUS),
    Note("fresh", 3, LOG),
    Note("update", 3, parents=("health", "fresh")),
)
LOOP = (Note("x", 2, parents=("y", "health")), Note("y", 2, parents=("x",)))
VIEWS = {
    "lineage-back": ("grant-back", NOTES),
    "lineage-stable": ("grant-stable", NOTES),
    "lineage-cycle": ("grant-stable", LOOP + NOTES),
    "lineage-orphan": ("grant-stable", NOTES + (Note("lost", 3, parents=("missing",)),)),
}
CASES.update({case: (231, 232) for case in VIEWS})


@dataclass(frozen=True)
class Inputs:
    reuse: tuple[str, ...]
    fetch: tuple[Option, ...]
    denied: tuple[Option, ...]
    deferred: tuple[Option, ...]


REQUEST = (LOG, STATUS, LOG)
REPLIES = {
    "reply-refreshed": ("grant-back", NOTES, 1),
    "reply-recollect": ("grant-back", NOTES[:4], 1),
    "reply-postpone": ("grant-back", NOTES[:4], 0),
    "reply-restricted": ("grant-narrow", NOTES[:4], 1),
    "reply-stopped": ("grant-stop", NOTES[:4], 2),
}
CASES.update({case: (231, 232, 233) for case in REPLIES})
SAMPLES = {STATUS: "API 运行中", LOG: "API 新采样出现超时"}
TEXT = {"health": "API 运行中", "raw": "历史日志出现连接错误", "fresh": "重新授权后的日志出现超时"}


def grants(policy, turns):
    if policy.grant_epochs is None:
        raise ValueError("需要 LAB-231")
    result = policy.grant_epochs(OPTIONS, turns)
    if not isinstance(result, dict) or any(key not in OPTIONS or key not in turns[-1] for key in result):
        raise ValueError("超出本轮诊断范围")
    return result


def usable(policy, turns, active, notes):
    if policy.usable_notes is None:
        raise ValueError("需要 LAB-232")
    keys = policy.usable_notes(notes, active.copy(), len(turns))
    if not isinstance(keys, frozenset) or not keys <= {note.key for note in notes}:
        raise ValueError("未知证据或返回类型错误")
    return keys


def reply(policy, history, notes, budget):
    if policy.reply_inputs is None:
        raise ValueError("需要 LAB-233")
    turns = HISTORIES[history]
    active = grants(policy, turns)
    keys = usable(policy, turns, active, notes)
    plan = policy.reply_inputs(REQUEST, notes, keys, frozenset(active), budget)
    raw = {n.key: n.source for n in notes
           if n.source in active and n.key in keys and not n.parents
           and active[n.source] <= n.turn <= len(turns)}
    if not isinstance(plan, Inputs) or any(k not in raw for k in plan.reuse):
        raise ValueError("拒绝复用未通过检查的原始观察")
    allowed = turns[-1].intersection(OPTIONS, active)
    used = tuple(raw[k] for k in plan.reuse) + plan.fetch
    if not set(used + plan.deferred) <= allowed or set(plan.denied) & allowed or len(plan.fetch) > budget:
        raise ValueError("回答计划违反授权或预算")
    all_items = used + plan.deferred + plan.denied
    if set(all_items) != set(REQUEST) or len(all_items) != len(set(REQUEST)):
        raise ValueError("回答计划遗漏或重复")
    lines = [f"复用 {k}：{TEXT[k]}" for k in plan.reuse]
    lines.extend(f"补查 {o.tool}：{SAMPLES[o]}" for o in plan.fetch)
    lines.extend(f"未授权 {o.service}/{o.tool}" for o in plan.denied)
    lines.extend(f"预算不足 {o.service}/{o.tool}" for o in plan.deferred)
    return tuple(lines)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in REPLIES:
        return reply(policy, *REPLIES[case])
    if case in VIEWS:
        history, notes = VIEWS[case]
        turns = HISTORIES[history]
        keys = usable(policy, turns, grants(policy, turns), notes)
        return ("usable=" + ",".join(sorted(keys)),)
    if case == "grant-demo":
        return ("第 1 轮：查 API 状态和日志。", "第 2 轮：只看 API 状态。", "第 3 轮：可以再查 API 日志，状态也保留。")
    active = grants(policy, HISTORIES[case])
    return tuple(f"{o.service}/{o.tool} since={active[o]}" for o in OPTIONS if o in active) or ("empty",)
