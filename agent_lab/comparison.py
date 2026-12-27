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
FIXED = Draft((3, 6), "relative", 750)
BAD = DRAFTS["draft-relative"]
CAUSE = DRAFTS["draft-cause"]
SCRIPTS = {"rewrite-fixed": (CAUSE, BAD, FIXED), "rewrite-cycle": (CAUSE, BAD, CAUSE, FIXED),
           "rewrite-limit": (CAUSE, BAD), "rewrite-first": (DRAFTS["draft-points"],)}
CASES.update({case: (129, 130, 131, 132) for case in SCRIPTS})


def rewrite(policy, script):
    if policy.redraft is None:
        raise ValueError("需要 LAB-132")
    proposals, checks, lines = [], [], []

    def propose(feedback):
        if len(proposals) >= len(script) or len(proposals) != len(checks) or "ok" in checks:
            raise ValueError("不能继续请求草稿")
        if feedback != (checks[-1] if checks else None):
            raise ValueError("请传入上一轮的反馈")
        draft = script[len(proposals)]
        proposals.append(draft)
        lines.append(f"round={len(proposals)} feedback={feedback}")
        return draft

    def inspect(draft):
        if (len(proposals) != len(checks) + 1 or draft != proposals[-1]
                or draft in proposals[:-1]):
            raise ValueError("只能审核最新且未重复的提议")
        code = review(policy, draft)
        checks.append(code)
        lines.append("review=" + code)
        return code

    result = policy.redraft(len(script), propose, inspect)
    if result is None:
        return (*lines, "manual review")
    if not checks or checks[-1] != "ok" or result != proposals[-1]:
        raise ValueError("不可交付未经审核通过的草稿")
    amount = (f"变化 {result.amount:+d} 个百分点" if result.metric == "points"
              else f"相对变化 {result.amount / 10:+.1f}%")
    return (*lines, f"磁盘使用率{amount} [{result.refs[0]},{result.refs[1]}]")


def review(policy, draft, history=HISTORY):
    if policy.check_draft is None:
        raise ValueError("需要 LAB-131")
    pair = resolve(policy, draft.refs, history)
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


def resolve(policy, refs, history=HISTORY):
    if policy.disk_pair is None:
        raise ValueError("需要 LAB-129")
    values = policy.disk_pair(history, (EDIT, NEW), refs)
    if values is not None and (not isinstance(values, tuple) or len(values) != 2 or
                               any(type(v) is not int or not 0 <= v <= 100 for v in values)):
        raise ValueError("需要两个整数百分数或 None")
    return values


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in SCRIPTS:
        return rewrite(policy, SCRIPTS[case])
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
