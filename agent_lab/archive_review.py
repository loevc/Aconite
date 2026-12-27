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


def initial(policy):
    return {key: states(policy, attempts) for key, attempts in LOGS.items()}


def narrow(policy, before, facts):
    if policy.narrow_states is None:
        raise ValueError("需要 LAB-190")
    return policy.narrow_states(before.copy(), ALL, facts)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "archive-demo":
        return (f"direct=ok requests={','.join(HITS)}", "r9 direct=timeout mirror=ok",
                "r10 direct=timeout mirror=timeout", "monitor r1 mirror=online r2 mirror=offline")
    after = narrow(policy, initial(policy), PATCHES[case])
    if after is None:
        return ("conflict",)
    return tuple(f"{key} possibilities={len(after[key])}" for key in ("r1", "r2", "r3"))
