"""仅在内存中模拟灰度控制器与跨轮会话。"""

from dataclasses import dataclass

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


def update(policy, messages):
    if policy.apply_advice is None:
        raise ValueError("需要 LAB-196")
    current = START
    for message in messages:
        current = policy.apply_advice(current, message)
    return current


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "release-demo":
        return (f"start={START}", *(f"received={m}" for m in (STOP, EXPAND, REOPEN[-1])))
    current = update(policy, UPDATES[case])
    return (f"revision={current.revision} new={current.percent}% floor={current.floor}",)
