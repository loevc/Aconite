"""从两轮只读诊断中复核模型提出的磁盘使用率变化。"""

from dataclasses import dataclass

from .consistency import EDIT, FRESH, NEW, sample
from .runtime import Policies


HISTORY = sample(EDIT, EDIT, EDIT) + FRESH
PAIRS = {"pair-valid": (3, 6), "pair-swapped": (6, 3), "pair-logs": (2, 6)}
CASES = {case: (129,) for case in PAIRS}
CASES["pair-demo"] = ()
MEASURES = {"delta-up": (20, 35), "delta-down": (16, 15), "delta-zero": (0, 7)}
CASES.update({case: (130,) for case in MEASURES})


@dataclass(frozen=True)
class Change:
    points: int
    relative_tenths: int | None


@dataclass(frozen=True)
class Draft:
    refs: tuple[int, ...]
    metric: str
    amount: int
    cause: str = ""


DRAFTS = {"draft-points": Draft((3, 6), "points", 15),
          "draft-relative": Draft((3, 6), "relative", 150),
          "draft-cause": Draft((3, 6), "points", 15, "restart"),
          "draft-reversed": Draft((6, 3), "points", -15)}
CASES.update({case: (129, 130, 131) for case in DRAFTS})
VERDICTS = ("refs", "cause", "metric", "undefined", "amount", "ok")


def review(policy, draft):
    if policy.check_draft is None:
        raise ValueError("需要 LAB-131")
    pair = resolve(policy, draft.refs)
    change = None if pair is None else measure(policy, pair)
    verdict = policy.check_draft(draft, change)
    if verdict not in VERDICTS:
        raise ValueError("未知的草稿审核结果")
    return verdict


def measure(policy, pair):
    if policy.measure_change is None:
        raise ValueError("需要 LAB-130")
    result = policy.measure_change(*pair)
    if (not isinstance(result, Change) or type(result.points) is not int or
            (result.relative_tenths is not None and type(result.relative_tenths) is not int)):
        raise ValueError("需要整数单位的 Change")
    return result


def resolve(policy, refs):
    if policy.disk_pair is None:
        raise ValueError("需要 LAB-129")
    values = policy.disk_pair(HISTORY, (EDIT, NEW), refs)
    if values is not None and (not isinstance(values, tuple) or len(values) != 2 or
                               any(type(v) is not int or not 0 <= v <= 100 for v in values)):
        raise ValueError("需要两个整数百分数或 None")
    return values


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in DRAFTS:
        return ("review=" + review(policy, DRAFTS[case]),)
    if case in MEASURES:
        change = measure(policy, MEASURES[case])
        ticks = change.relative_tenths
        relative = "undefined" if ticks is None else f"{ticks / 10:+.1f}%"
        return (f"points={change.points:+d} relative={relative}",)
    if case == "pair-demo":
        return tuple(f"[{i}] {r.version.boot}/{r.version.revision} {r.event.tool}={r.event.value}"
                     for i, r in enumerate(HISTORY, 1)) + (
            "草稿甲：磁盘使用率上升 15 个百分点。[3,6]",
            "草稿乙：磁盘使用率相对上升 15%。[3,6]",)
    values = resolve(policy, PAIRS[case])
    return ("invalid references" if values is None else f"{values[0]}% -> {values[1]}%",)
