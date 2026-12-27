"""按稳定序号分批检查复制计划。候选顺序由预录脚本决定。"""

from math import prod

from .runtime import Policies
from .write_quota import WAVES


MIXED = WAVES["reach-mixed"]
INDEXES = {"rank-first": 0, "rank-carry": 2, "rank-last": 5, "rank-end": 6}
CASES = {case: (222,) for case in INDEXES}
CASES["rank-demo"] = ()


def locate(policy, waves, index):
    if policy.plan_at is None:
        raise ValueError("需要 LAB-222")
    return policy.plan_at(waves, index)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "rank-demo":
        return tuple(" / ".join(item.code for item in wave) for wave in MIXED) + (
            f"candidates={prod(map(len, MIXED))}",)
    path = locate(policy, MIXED, INDEXES[case])
    return ("end" if path is None else "/".join(item.code for item in path),)
