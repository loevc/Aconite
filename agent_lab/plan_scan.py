"""按稳定序号分批检查复制计划。候选顺序由预录脚本决定。"""

from dataclasses import dataclass
from math import prod

from .runtime import Policies
from .write_quota import START, WAVES, reserve


MIXED = WAVES["reach-mixed"]
INDEXES = {"rank-first": 0, "rank-carry": 2, "rank-last": 5, "rank-end": 6}
CASES = {case: (222,) for case in INDEXES}
CASES["rank-demo"] = ()


@dataclass(frozen=True)
class Cursor:
    offset: int = 0
    witnesses: tuple[tuple[int, int], ...] = ()


BATCHES = {"batch-zero": (0,), "batch-short": (2,), "batch-resume": (3, 1, 2), "batch-all": (8,)}
CASES.update({case: (219, 222, 223) for case in BATCHES})


def locate(policy, waves, index):
    if policy.plan_at is None:
        raise ValueError("需要 LAB-222")
    return policy.plan_at(waves, index)


def batch(policy, waves, cursor, budget):
    if policy.scan_batch is None:
        raise ValueError("需要 LAB-223")
    total = prod(map(len, waves))
    attempted = []

    def probe(index):
        if (type(index) is not int or index != cursor.offset + len(attempted)
                or len(attempted) >= budget or index >= total):
            raise ValueError("候选重复、跳号或越界")
        attempted.append(index)
        path = locate(policy, waves, index)
        if path is None or len(path) != len(waves):
            raise ValueError("候选不完整")
        state = START
        for wave, choice in zip(waves, path):
            if choice not in wave:
                raise ValueError("方案不属于当前轮")
            state = reserve(policy, state, choice)
            if state is None:
                return None
        return state.free.count(0)

    result = policy.scan_batch(cursor, total, budget, probe)
    if result.offset != cursor.offset + len(attempted) or result.offset != min(total, cursor.offset + budget):
        raise ValueError("进度与实际尝试不符")
    return result


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in BATCHES:
        cursor = Cursor()
        lines = []
        for budget in BATCHES[case]:
            cursor = batch(policy, MIXED, cursor, budget)
            lines.append(f"offset={cursor.offset} witnesses={cursor.witnesses}")
        return tuple(lines)
    if case == "rank-demo":
        return tuple(" / ".join(item.code for item in wave) for wave in MIXED) + (
            f"candidates={prod(map(len, MIXED))}",)
    path = locate(policy, MIXED, INDEXES[case])
    return ("end" if path is None else "/".join(item.code for item in path),)
