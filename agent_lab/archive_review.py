"""按请求关联同期采集的旁路监测记录，补充旧计划未执行的工具状态。"""

from dataclasses import dataclass

from .partial_logs import HIT, MISS, RESCUE, states
from .runtime import Policies
from .shared_outages import ALL


@dataclass(frozen=True)
class Fact:
    request: str
    tool: str
    online: bool


Possibilities = dict[str, tuple[frozenset[str], ...]]
HITS = tuple(f"r{i}" for i in range(1, 9))
LOGS = {**dict.fromkeys(HITS, HIT), "r9": RESCUE, "r10": MISS}
YES = Fact("r1", "mirror", True)
NO = Fact("r2", "mirror", False)
PATCHES = {
    "archive-one": (YES,),
    "archive-copy": (YES, NO, YES),
    "archive-clash": (YES, Fact("r9", "mirror", False)),
}
CASES = {case: (187, 190) for case in PATCHES}
CASES["archive-demo"] = ()


@dataclass(frozen=True)
class Page:
    key: str
    cost: int
    requests: frozenset[str]


PAGES = (Page("a", 2, frozenset(HITS[:4])),
         Page("b", 2, frozenset(("r1", "r2", "r5", "r6"))),
         Page("c", 2, frozenset(("r3", "r4", "r7", "r8"))),
         Page("d", 1, frozenset(HITS[:2])))
BUDGETS = {"pages-single": 1, "pages-tie": 2, "pages-mixed": 3, "pages-complete": 4}
CASES.update({case: (191,) for case in BUDGETS})


def select(policy, widths, budget):
    if policy.archive_pages is None:
        raise ValueError("需要 LAB-191")
    keys = policy.archive_pages(PAGES, widths.copy(), budget)
    index = {page.key: page for page in PAGES}
    if keys != tuple(sorted(set(keys))) or any(k not in index for k in keys):
        raise ValueError("需要按字典序返回唯一的已知页名")
    pages = tuple(index[k] for k in keys)
    if sum(p.cost for p in pages) > budget:
        raise ValueError("归档读取超支")
    return pages


def initial(policy):
    return {key: states(policy, attempts) for key, attempts in LOGS.items()}


def narrow(policy, before, facts):
    if policy.narrow_states is None:
        raise ValueError("需要 LAB-190")
    return policy.narrow_states(before.copy(), ALL, facts)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in BUDGETS:
        pages = select(policy, dict.fromkeys(HITS, 3), BUDGETS[case])
        covered = frozenset().union(*(p.requests for p in pages))
        return (f"pages={','.join(p.key for p in pages)} requests={len(covered)}",)
    if case == "archive-demo":
        return (f"direct=ok requests={','.join(HITS)}", "r9 direct=timeout mirror=ok",
                "r10 direct=timeout mirror=timeout", "monitor r1 mirror=online r2 mirror=offline")
    after = narrow(policy, initial(policy), PATCHES[case])
    if after is None:
        return ("conflict",)
    return tuple(f"{key} possibilities={len(after[key])}" for key in ("r1", "r2", "r3"))
