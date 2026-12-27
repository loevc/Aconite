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
    snapshot: str = "snapshot-1"
    rule: int = 1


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
GREEDY = {"shrink-warm": TRACE, "shrink-cold": TRACE[-1:], "shrink-direct": (TRACE[0], *TRACE[3:])}
CASES.update({case: (137, 138) for case in GREEDY})
EXACT = {"shortest-warm": TRACE, "shortest-delayed": TRACE[1:]}
CASES.update({case: (137, 139) for case in EXACT})
CASES["shortest-compare"] = (137, 138, 139)
FIXES = {"cache-direct": (TRACE[0], TRACE[-1]), "cache-delayed": (TRACE[1], TRACE[2], TRACE[-1]),
         "cache-repeat": (TRACE[0], Step("f", "review", GOOD, "ok")),
         "cache-version": (TRACE[0], Step("g", "review", GOOD, "ok", "snapshot-2"),
                           Step("h", "review", GOOD, "ok", rule=2))}
CASES.update({case: (140,) for case in FIXES})
CASES["cache-verify"] = (137, 139, 140)


def replay(steps, key_fn=None, hits=None):
    cache, pending, checks = {}, {}, []
    for step in steps:
        if step.action == "flush":
            cache.update(pending)
            pending.clear()
            continue
        draft = step.draft
        if key_fn is None:
            key = (draft.metric, draft.amount)  # 故障样本，故意忽略引用
        else:
            key = key_fn(step.snapshot, step.rule, draft)
            try:
                hash(key)
            except TypeError as exc:
                raise ValueError("审核缓存键必须可哈希") from exc
        if step.action == "queue":
            pending[key] = step.expected
        else:
            if hits is not None and key in cache:
                hits.append(step.key)
            actual = cache.setdefault(key, step.expected)
            checks.append(Check(step.key, step.expected, actual))
    return tuple(checks)


def minimize(policy, steps, reducer):
    if policy.fingerprint is None or reducer is None:
        raise ValueError("请补齐失败判定和轨迹缩减策略")
    keys = tuple(step.key for step in steps)
    trials = {}

    def test(candidate):
        if not isinstance(candidate, tuple) or tuple(k for k in keys if k in candidate) != candidate:
            raise ValueError("只能保留原轨迹的有序子序列")
        if candidate not in trials:
            subset = tuple(step for step in steps if step.key in candidate)
            trials[candidate] = policy.fingerprint(replay(subset))
        return trials[candidate]

    target = test(keys)
    if target is None:
        return None, len(trials)
    result = reducer(keys, lambda candidate: test(candidate) == target)
    if test(result) != target:
        raise ValueError("缩减结果未复现原始失败")
    return result, len(trials)


def reduce_trace(policy, steps, reducer):
    result, count = minimize(policy, steps, reducer)
    if result is None:
        return ("pass",)
    return ("keep=" + ",".join(result), f"replays={count}")


def repaired(policy, steps):
    if policy.review_key is None:
        raise ValueError("需要 LAB-140")
    hits = []
    checks = replay(steps, policy.review_key, hits)
    failed = [r.key for r in checks if r.actual != r.expected]
    return f"hits={len(hits)} failed={','.join(failed) or 'none'}"


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in FIXES:
        return (repaired(policy, FIXES[case]),)
    if case == "cache-verify":
        keys, _ = minimize(policy, TRACE, policy.shortest_trace)
        if keys is None:
            raise ValueError("原始故障没有复现")
        subset = tuple(step for step in TRACE if step.key in keys)
        return ("keep=" + ",".join(keys), "short " + repaired(policy, subset),
                "full " + repaired(policy, TRACE), "delayed " + repaired(policy, FIXES["cache-delayed"]))
    if case in EXACT:
        return reduce_trace(policy, EXACT[case], policy.shortest_trace)
    if case == "shortest-compare":
        return tuple(name + " " + " ".join(reduce_trace(policy, TRACE, reducer))
                     for name, reducer in (("greedy", policy.shrink_trace), ("exact", policy.shortest_trace)))
    if case in GREEDY:
        return reduce_trace(policy, GREEDY[case], policy.shrink_trace)
    if case == "trace-demo":
        return tuple(f"{mode} {r.key} expected={r.expected} actual={r.actual}"
                     for mode, steps in SCENES.items() for r in replay(steps))
    if policy.fingerprint is None:
        raise ValueError("需要 LAB-137")
    failure = policy.fingerprint(replay(SCENES[case]))
    if failure is not None and not isinstance(failure, Check):
        raise ValueError("需要失败记录或 None")
    return (f"first={failure.key} {failure.expected}->{failure.actual}" if failure else "pass",)
