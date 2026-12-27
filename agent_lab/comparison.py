"""从两轮只读诊断中复核模型提出的磁盘使用率变化。"""

from .consistency import EDIT, FRESH, NEW, sample
from .runtime import Policies


HISTORY = sample(EDIT, EDIT, EDIT) + FRESH
PAIRS = {"pair-valid": (3, 6), "pair-swapped": (6, 3), "pair-logs": (2, 6)}
CASES = {case: (129,) for case in PAIRS}
CASES["pair-demo"] = ()


def resolve(policy, refs):
    if policy.disk_pair is None:
        raise ValueError("需要 LAB-129")
    values = policy.disk_pair(HISTORY, (EDIT, NEW), refs)
    if values is not None and (not isinstance(values, tuple) or len(values) != 2 or
                               any(type(v) is not int or not 0 <= v <= 100 for v in values)):
        raise ValueError("需要两个整数百分数或 None")
    return values


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "pair-demo":
        return tuple(f"[{i}] {r.version.boot}/{r.version.revision} {r.event.tool}={r.event.value}"
                     for i, r in enumerate(HISTORY, 1)) + (
            "草稿甲：磁盘使用率上升 15 个百分点。[3,6]",
            "草稿乙：磁盘使用率相对上升 15%。[3,6]",)
    values = resolve(policy, PAIRS[case])
    return ("invalid references" if values is None else f"{values[0]}% -> {values[1]}%",)
