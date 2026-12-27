"""用证据重排与单字段变异测试对比报告审核器。"""

from .comparison import DRAFTS, HISTORY, Draft
from .runtime import Policies


BASE = DRAFTS["draft-points"]
ORDERS = {"permute-reverse": (6, 5, 4, 3, 2, 1), "permute-mix": (3, 1, 6, 4, 2, 5)}
CASES = {case: (133,) for case in ORDERS}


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
    rows, draft = permute(policy, ORDERS[case])
    return tuple(f"[{i}] {rows[i - 1].event.tool}={rows[i - 1].event.value}" for i in draft.refs)
