"""离线灰度评估。工单按首次分配统计，两个计划的回执可能晚到或重复。"""

from dataclasses import dataclass
from fractions import Fraction

from .partial_logs import ORIGINAL, SWAP
from .runtime import Policies


@dataclass(frozen=True)
class Assignment:
    ticket: str
    segment: str
    arm: str


@dataclass(frozen=True)
class Receipt:
    ticket: str
    served_by: str
    success: bool
    at: int


@dataclass(frozen=True)
class Count:
    hits: int
    total: int


Counts = dict[tuple[str, str], Count]
ROSTER = (Assignment("a", "easy", "old"), Assignment("b", "easy", "new"),
          Assignment("c", "easy", "new"), Assignment("d", "hard", "old"))
FIRST = Receipt("a", "old", True, 8)
FALLBACK = Receipt("b", "old", True, 10)
LATE = Receipt("c", "new", True, 11)
LOG = (LATE, FIRST, FALLBACK, FIRST)
WINDOWS = {"trial-open": 9, "trial-close": 10, "trial-later": 11}
CASES = {case: (193,) for case in WINDOWS}
CASES["trial-demo"] = ()


@dataclass(frozen=True)
class Lift:
    overall: Fraction
    segments: tuple[tuple[str, Fraction], ...]


# 每个难度下依次给出旧组和新组的 (按时成功数, 分配数)。
SKEW = {"easy": ((2, 2), (7, 8)), "hard": ((2, 8), (0, 2))}
GOOD = {"easy": ((3, 4), (4, 4)), "hard": ((2, 4), (2, 4))}
THIN = {"easy": ((3, 4), (4, 4)), "hard": ((1, 2), (1, 1))}
EQUAL = {"easy": 1, "hard": 1}
MIXES = {"mix-even": (SKEW, EQUAL), "mix-hard": (SKEW, {"easy": 1, "hard": 3}),
         "mix-good": (GOOD, EQUAL), "mix-thin": (THIN, EQUAL)}
CASES.update({case: (193, 194) for case in MIXES})
CASES["mix-demo"] = ()
MASKED = {"easy": ((0, 4), (4, 4)), "hard": ((3, 4), (2, 4))}
SERIES = {
    "rollout-expand": (GOOD, GOOD, THIN),
    "rollout-harm": (GOOD, MASKED, GOOD),
    "rollout-break": (GOOD, THIN, GOOD),
    "rollout-recover": (GOOD, THIN, GOOD, GOOD),
    "rollout-skew": (SKEW, GOOD, GOOD),
}
CASES.update({case: (193, 194, 195) for case in SERIES})


def monitor(policy, batches):
    if policy.rollout_gate is None:
        raise ValueError("需要 LAB-195")
    trace = []

    def stream():
        for number, spec in enumerate(batches, 1):
            lift = evaluate(policy, spec, EQUAL, str(number))
            if lift is None:
                trace.append(f"batch={number} insufficient")
            else:
                detail = " ".join(f"{s}={v}" for s, v in lift.segments)
                trace.append(f"batch={number} adjusted={lift.overall} {detail}")
            yield lift

    action = policy.rollout_gate(stream())
    if action not in ("expand", "rollback", "hold"):
        raise ValueError("未知灰度建议")
    return (*trace, f"recommend={action}")


def batch(spec, prefix):
    roster, log = [], []
    for segment, arms in spec.items():
        for arm, (hits, total) in zip(("old", "new"), arms):
            for index in range(total):
                ticket = f"{prefix}-{segment}-{arm}-{index}"
                roster.append(Assignment(ticket, segment, arm))
                log.append(Receipt(ticket, arm, index < hits, 10))
    return tuple(roster), tuple(log)


def evaluate(policy, spec, weights, prefix):
    if policy.adjusted_lift is None:
        raise ValueError("需要 LAB-194")
    counts = tally(policy, *batch(spec, prefix), 10)
    return policy.adjusted_lift(counts, weights.copy(), 2)


def tally(policy, roster, log, cutoff):
    if policy.trial_counts is None:
        raise ValueError("需要 LAB-193")
    return policy.trial_counts(roster, log, cutoff)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in SERIES:
        return monitor(policy, SERIES[case])
    if case == "mix-demo":
        roster, log = batch(SKEW, case)
        lines = []
        for arm in ("old", "new"):
            for label in ("easy", "hard", "all"):
                outcomes = [r.success for a, r in zip(roster, log)
                            if a.arm == arm and label in ("all", a.segment)]
                lines.append(f"{arm}/{label}={sum(outcomes)}/{len(outcomes)}")
        return tuple(lines)
    if case in MIXES:
        result = evaluate(policy, *MIXES[case], case)
        if result is None:
            return ("insufficient",)
        return (f"adjusted={result.overall}", *(f"{s}={v}" for s, v in result.segments))
    if case == "trial-demo":
        return (f"old={ORIGINAL} new={SWAP} cutoff=10",
                *(f"{r.ticket} {r.segment} assigned={r.arm}" for r in ROSTER),
                *(f"{r.ticket} served={r.served_by} success={r.success} at={r.at}" for r in LOG))
    counts = tally(policy, ROSTER, LOG, WINDOWS[case])
    return tuple(f"{s}/{arm}={c.hits}/{c.total}" for (s, arm), c in sorted(counts.items()))
