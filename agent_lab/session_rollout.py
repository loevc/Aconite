"""仅在内存中模拟灰度控制器与跨轮会话。"""

from dataclasses import dataclass

from .partial_logs import ORIGINAL, SWAP
from .rollout import EQUAL, SERIES, evaluate
from .runtime import Policies


@dataclass(frozen=True)
class Release:
    revision: int
    percent: int
    floor: int


@dataclass(frozen=True)
class Advice:
    base: int
    action: str


START = Release(7, 20, 0)
EXPAND = Advice(7, "expand")
STOP = Advice(7, "rollback")
REOPEN = (STOP, Advice(8, "expand"))
UPDATES = {
    "release-copy": (EXPAND, EXPAND),
    "release-stale": (STOP, EXPAND),
    "release-reopen": REOPEN,
    "release-hold": (Advice(7, "hold"), EXPAND),
}
CASES = {case: (196,) for case in UPDATES}
CASES["release-demo"] = ()


@dataclass(frozen=True)
class Binding:
    session: str
    arm: str
    revision: int


OLD = Binding("s1", "old", 7)
NEW = Binding("s1", "new", 7)
SESSIONS = {
    "pin-existing": ((EXPAND,), 30, OLD),
    "pin-fresh": ((EXPAND,), 30, None),
    "pin-missed": (REOPEN, 10, NEW),
    "pin-reopened": (REOPEN, 10, None),
    "pin-edge": (REOPEN, 25, None),
}
CASES.update({case: (196, 197) for case in SESSIONS})


@dataclass(frozen=True)
class Dispatch:
    tool: str
    status: str


PENDING = Dispatch("mirror", "pending")
TIMEOUT = Dispatch("mirror", "timeout")
RESUMES = {
    "handover-wait": ("rollout-harm", NEW, 10, (PENDING,)),
    "handover-success": ("rollout-harm", NEW, 10, (Dispatch("mirror", "ok"),)),
    "handover-retry": ("rollout-harm", NEW, 10, (TIMEOUT,)),
    "handover-done": ("rollout-harm", NEW, 10, (TIMEOUT, Dispatch("direct", "timeout"))),
    "handover-sticky": ("rollout-expand", OLD, 30, ()),
    "handover-start": ("rollout-expand", None, 30, ()),
}
CASES.update({case: tuple(range(193, 199)) for case in RESUMES})


def resolve_order(policy, series, saved, bucket):
    if policy.rollout_gate is None:
        raise ValueError("需要 LAB-195")
    batches = (evaluate(policy, spec, EQUAL, f"{series}-{i}")
               for i, spec in enumerate(SERIES[series], 1))
    advice = Advice(START.revision, policy.rollout_gate(batches))
    current = update(policy, (advice,))
    binding = bind(policy, current, bucket, saved)
    order = ORIGINAL if binding.arm == "old" else SWAP
    return order, f"{advice.action} release={current.revision} {binding.arm}@{binding.revision}"


def resume(policy, series, saved, bucket, history):
    if policy.resume_call is None:
        raise ValueError("需要 LAB-198")
    order, summary = resolve_order(policy, series, saved, bucket)
    action = policy.resume_call(order, history)
    if action not in ("wait", "finish", "exhausted", *order):
        raise ValueError("未知恢复动作")
    if action in order and any(d.tool == action for d in history):
        raise ValueError("禁止重复发起工具调用")
    return (summary, f"next={action}")


def bind(policy, current, bucket, saved):
    if policy.bind_session is None:
        raise ValueError("需要 LAB-197")
    binding = policy.bind_session(current, "s1", bucket, saved)
    if binding.session != "s1" or binding.arm not in ("old", "new"):
        raise ValueError("会话绑定无效")
    return binding


def update(policy, messages):
    if policy.apply_advice is None:
        raise ValueError("需要 LAB-196")
    current = START
    for message in messages:
        current = policy.apply_advice(current, message)
    return current


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in RESUMES:
        return resume(policy, *RESUMES[case])
    if case in SESSIONS:
        messages, bucket, saved = SESSIONS[case]
        current = update(policy, messages)
        result = bind(policy, current, bucket, saved)
        return (f"release={current.revision} session={result.session} {result.arm}@{result.revision}",)
    if case == "release-demo":
        return (f"start={START}", *(f"received={m}" for m in (STOP, EXPAND, REOPEN[-1])))
    current = update(policy, UPDATES[case])
    return (f"revision={current.revision} new={current.percent}% floor={current.floor}",)
