"""按请求关联同期采集的旁路监测记录，补充旧计划未执行的工具状态。"""

from dataclasses import dataclass
from fractions import Fraction

from .partial_logs import HIT, MISS, ORIGINAL, RESCUE, SWAP, states
from .runtime import Policies
from .shared_outages import ALL
from .timed_refresh import ROUTES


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
RUNS = {
    "inspect-early": (4, frozenset({"r1", "r5"}), None),
    "inspect-all": (4, frozenset(), None),
    "inspect-short": (3, frozenset(), None),
    "inspect-clash": (4, frozenset(), "c"),
}
CASES.update({case: tuple(range(187, 193)) for case in RUNS})


def run_review(policy, budget, online, corrupt):
    if policy.inspect_history is None:
        raise ValueError("需要 LAB-192")
    if policy.paired_gain is None or policy.gain_review is None:
        raise ValueError("需要 LAB-188 和 LAB-189")
    trace = []
    queue = None
    costs = {r.name: r.cost for r in ROUTES}

    def assess(current):
        gains = {k: policy.paired_gain(current[k], ORIGINAL, SWAP, costs.copy(), 5) for k in LOGS}
        verdict = policy.gain_review(tuple((1, g) for g in gains.values()), Fraction(0))
        trace.append(f"mean=[{verdict.low},{verdict.high}] {verdict.action}")
        return verdict, {k: g.high - g.low for k, g in gains.items()}

    def choose(widths):
        nonlocal queue
        if queue is not None:
            raise ValueError("只规划一次")
        pages = select(policy, widths, budget)
        queue = list(pages)
        return pages

    def read(current, page):
        nonlocal budget
        if not queue or queue[0] != page:
            raise ValueError("只能按计划顺序读取")
        queue.pop(0)
        budget -= page.cost
        trace.append(f"page={page.key} balance={budget}")
        facts = tuple(Fact(k, "mirror", k in online) for k in sorted(page.requests))
        if page.key == corrupt:
            facts += (Fact(facts[0].request, "mirror", not facts[0].online),)
        return narrow(policy, current, facts)

    action = policy.inspect_history(initial(policy), assess, choose, read)
    if action not in ("switch", "keep", "inspect", "conflict"):
        raise ValueError("未知复评结果")
    return (*trace, f"result={action} balance={budget}")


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
    if case in RUNS:
        return run_review(policy, *RUNS[case])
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
