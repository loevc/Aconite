"""用证据重排与单字段变异测试对比报告审核器。"""

from .comparison import DRAFTS, FIXED, HISTORY, Draft, review
from .runtime import Policies


BASE = DRAFTS["draft-points"]
ORDERS = {"permute-reverse": (6, 5, 4, 3, 2, 1), "permute-mix": (3, 1, 6, 4, 2, 5)}
CASES = {case: (133,) for case in ORDERS}
SEEDS = {"mutate-points": BASE, "mutate-relative": FIXED}
LABELS = ("refs", "cause", "metric", "amount")
CASES.update({case: (134,) for case in SEEDS})
GOLD = {"original": "ok", "swap": "refs", "reason": "cause", "unit": "metric", "offset": "amount"}
BASELINE = {**GOLD, "reason": "ok", "offset": "metric"}
TRIALS = {"trial-clean": GOLD, "trial-trade": {**GOLD, "swap": "ok", "offset": "metric"},
          "trial-code": {**BASELINE, "offset": "refs"}}
CASES.update({case: (135,) for case in TRIALS})
PROBES = {"probe-live": None, "probe-fault": "swap"}
CASES.update({case: (129, 130, 131, 133, 134, 135, 136) for case in PROBES})


def probe(policy, fault):
    if policy.order_probe is None:
        raise ValueError("需要 LAB-136")
    layouts = {}
    for name, order in ORDERS.items():
        rows, seed = permute(policy, order)
        layouts[name] = rows, dict(zip(GOLD, (seed, *variants(policy, seed)), strict=True))
    observed = {name: {} for name in layouts}

    def evaluate(name, key):
        if name not in layouts or key not in GOLD or key in observed[name]:
            raise ValueError("只能检查已登记的组合一次")
        rows, drafts = layouts[name]
        code = review(policy, drafts[key], rows)
        if name == "permute-mix" and key == fault:
            code = "ok"
        observed[name][key] = code
        return code

    unstable = policy.order_probe(tuple(layouts), tuple(GOLD), evaluate)
    if any(set(results) != set(GOLD) for results in observed.values()):
        raise ValueError("未评测全部组合")
    if not isinstance(unstable, tuple) or any(k not in GOLD for k in unstable):
        raise ValueError("需要不稳定样本编号元组")
    lines = tuple(name + " " + " ".join(compare(policy, results)) for name, results in observed.items())
    return (*lines, "unstable=" + (",".join(unstable) or "none"))


def compare(policy, candidate):
    if policy.transitions is None:
        raise ValueError("需要 LAB-135")
    changes = policy.transitions(GOLD.copy(), BASELINE.copy(), candidate.copy())
    if not isinstance(changes, dict) or set(changes) != set(GOLD):
        raise ValueError("需要每个样本的变化类型")
    if any(v not in ("pass", "fix", "regression", "miss") for v in changes.values()):
        raise ValueError("未知的变化类型")
    return tuple(f"{key}={changes[key]}" for key in GOLD)


def variants(policy, seed):
    if policy.mutants is None:
        raise ValueError("需要 LAB-134")
    items = policy.mutants(seed)
    if (not isinstance(items, tuple) or len(items) != len(LABELS)
            or any(not isinstance(d, Draft) for d in items)):
        raise ValueError("需要四个草稿组成的元组")
    for label, draft in zip(LABELS, items):
        changed = [key for key in LABELS if getattr(seed, key) != getattr(draft, key)]
        if changed != [label]:
            raise ValueError(f"本例只应修改 {label}")
    return items


def permute(policy, order):
    if policy.remap_refs is None:
        raise ValueError("需要 LAB-133")
    draft = policy.remap_refs(BASE, order)
    rows = tuple(HISTORY[i - 1] for i in order)
    if not isinstance(draft, Draft) or not isinstance(draft.refs, tuple) or len(draft.refs) != 2:
        raise ValueError("需要含两条引用的草稿")
    if any(type(i) is not int or not 1 <= i <= len(rows) for i in draft.refs):
        raise ValueError("重排后的引用越界")
    return rows, draft


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in PROBES:
        return probe(policy, PROBES[case])
    if case in TRIALS:
        return compare(policy, TRIALS[case])
    if case in SEEDS:
        drafts = variants(policy, SEEDS[case])
        return tuple(f"{key}={getattr(d, key)}" for key, d in zip(LABELS, drafts))
    rows, draft = permute(policy, ORDERS[case])
    return tuple(f"[{i}] {rows[i - 1].event.tool}={rows[i - 1].event.value}" for i in draft.refs)
