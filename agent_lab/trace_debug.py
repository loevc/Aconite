"""带有故意遗漏字段的离线审核缓存，用于练习失败轨迹缩减。"""

from dataclasses import dataclass

from .comparison import DRAFTS, Draft
from .runtime import Policies


@dataclass(frozen=True)
class Step:
    key: str
    action: str
    draft: Draft | None
    expected: str | None


@dataclass(frozen=True)
class Check:
    key: str
    expected: str
    actual: str


GOOD = DRAFTS["draft-points"]
SWAP = Draft((6, 3), "points", 15)
TRACE = (Step("a", "review", GOOD, "ok"), Step("b", "queue", GOOD, "ok"),
         Step("c", "flush", None, None), Step("d", "review", DRAFTS["draft-relative"], "amount"),
         Step("e", "review", SWAP, "refs"))
SCENES = {"trace-warm": TRACE, "trace-cold": TRACE[-1:], "trace-delayed": TRACE[1:]}
CASES = {case: (137,) for case in SCENES}
CASES["trace-demo"] = ()


def replay(steps):
    cache, pending, checks = {}, {}, []
    for step in steps:
        if step.action == "flush":
            cache.update(pending)
            pending.clear()
            continue
        draft = step.draft
        key = (draft.metric, draft.amount)  # 故障样本，故意忽略引用
        if step.action == "queue":
            pending[key] = step.expected
        else:
            actual = cache.setdefault(key, step.expected)
            checks.append(Check(step.key, step.expected, actual))
    return tuple(checks)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "trace-demo":
        return tuple(f"{mode} {r.key} expected={r.expected} actual={r.actual}"
                     for mode, steps in SCENES.items() for r in replay(steps))
    if policy.fingerprint is None:
        raise ValueError("需要 LAB-137")
    failure = policy.fingerprint(replay(SCENES[case]))
    if failure is not None and not isinstance(failure, Check):
        raise ValueError("需要失败记录或 None")
    return (f"first={failure.key} {failure.expected}->{failure.actual}" if failure else "pass",)
