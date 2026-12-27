"""离线灰度评估。工单按首次分配统计，两个计划的回执可能晚到或重复。"""

from dataclasses import dataclass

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


def tally(policy, roster, log, cutoff):
    if policy.trial_counts is None:
        raise ValueError("需要 LAB-193")
    return policy.trial_counts(roster, log, cutoff)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "trial-demo":
        return (f"old={ORIGINAL} new={SWAP} cutoff=10",
                *(f"{r.ticket} {r.segment} assigned={r.arm}" for r in ROSTER),
                *(f"{r.ticket} served={r.served_by} success={r.success} at={r.at}" for r in LOG))
    counts = tally(policy, ROSTER, LOG, WINDOWS[case])
    return tuple(f"{s}/{arm}={c.hits}/{c.total}" for (s, arm), c in sorted(counts.items()))
