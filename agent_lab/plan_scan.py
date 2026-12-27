"""按稳定序号分批检查复制计划。候选顺序由预录脚本决定。"""

from dataclasses import dataclass
from math import prod

from .runtime import Policies
from .risk_answers import ANSWERS, Claim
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

RUNS = {
    "scan-pause": (MIXED, Claim("at_least", 1), 2),
    "scan-split": (MIXED, Claim("at_least", 1), 6),
    "scan-last": (MIXED, Claim("at_most", 2), 6),
    "scan-none": (WAVES["reach-blocked"], Claim("at_least", 0), 1),
    "scan-gap": (WAVES["reach-gap"], Claim("exactly", 1), 2),
}
CASES.update({case: (219, 221, 222, 223, 224) for case in RUNS})


def locate(policy, waves, index):
    if policy.plan_at is None:
        raise ValueError("需要 LAB-222")
    return policy.plan_at(waves, index)


def batch(policy, waves, cursor, budget):
    if policy.scan_batch is None:
        raise ValueError("需要 LAB-223")
    total = prod(map(len, waves))
    attempted = {}

    def probe(index):
        if (type(index) is not int or index != cursor.offset + len(attempted)
                or len(attempted) >= budget or index >= total):
            raise ValueError("候选重复、跳号或越界")
        attempted[index] = None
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
        attempted[index] = state.free.count(0)
        return attempted[index]

    result = policy.scan_batch(cursor, total, budget, probe)
    if result.offset != cursor.offset + len(attempted) or result.offset != min(total, cursor.offset + budget):
        raise ValueError("进度与实际尝试不符")
    previous = dict(cursor.witnesses)
    for count, index in result.witnesses:
        if type(count) is not int or type(index) is not int:
            raise ValueError("证据格式错误")
        if previous.get(count) != index and attempted.get(index) != count:
            raise ValueError("证据与探测结果不符")
    return result


def investigate(policy, waves, claim, budget):
    if policy.scan_decision is None or policy.explain_counts is None:
        raise ValueError("需要 LAB-221 和 LAB-224")
    total = prod(map(len, waves))
    cursor = Cursor()
    evidence = {}
    lines = []
    while True:
        for count, index in cursor.witnesses:
            if count not in evidence:
                if not 0 <= index < cursor.offset:
                    raise ValueError("不能引用未尝试的候选")
                path = locate(policy, waves, index)
                evidence[count] = tuple(item.code for item in path)
        finding = policy.explain_counts(evidence.copy(), claim)
        left = budget - cursor.offset
        action = policy.scan_decision(finding, total - cursor.offset, left)
        lines.append(f"checked={cursor.offset}/{total} budget={left} action={action}")
        if action == "pause":
            return (*lines, f"待续查 {cursor}")
        if action == "publish":
            labels = {**ANSWERS, "infeasible": "无可行计划"}
            lines.append(labels[finding.answer])
            for label, count in (("支持", finding.supports), ("反驳", finding.refutes)):
                if count is not None:
                    lines.append(f"{label} {count} 个卷：{'/'.join(evidence[count])}")
            return tuple(lines)
        if action != "probe" or left <= 0 or cursor.offset >= total:
            raise ValueError("无效动作或超出搜索边界")
        cursor = batch(policy, waves, cursor, 1)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in RUNS:
        return investigate(policy, *RUNS[case])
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
