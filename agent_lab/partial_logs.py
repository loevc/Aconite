"""用首个成功即停止的历史日志，离线比较备用工具顺序。"""

from dataclasses import dataclass
from fractions import Fraction

from .runtime import Policies
from .shared_outages import ALL
from .timed_refresh import ROUTES


@dataclass(frozen=True)
class Attempt:
    name: str
    success: bool


ORIGINAL = ("direct", "mirror")
HIT = (Attempt("direct", True),)
RESCUE = (Attempt("direct", False), Attempt("mirror", True))
MISS = (Attempt("direct", False), Attempt("mirror", False))
HISTORY = ((8, HIT), (1, RESCUE), (1, MISS))
TRACES = {"partial-hit": HIT, "partial-rescue": RESCUE, "partial-miss": MISS,
          "partial-cut": MISS[:1]}
CASES = {case: (187,) for case in TRACES}
CASES["partial-demo"] = ()
SWAP = ORIGINAL[::-1]
PAIRS = {
    "gain-hit": (HIT, ORIGINAL, SWAP),
    "gain-rescue": (RESCUE, ORIGINAL, SWAP),
    "gain-miss": (MISS, ORIGINAL, SWAP),
    "gain-common": (MISS, ("relay", "direct"), ("relay", "mirror")),
}
CASES.update({case: (187, 188) for case in PAIRS})
REVIEWS = {
    "gain-swap": (ORIGINAL, SWAP, Fraction(0)),
    "gain-add": (("direct",), ORIGINAL, Fraction(0)),
    "gain-remove": (ORIGINAL, ("direct",), Fraction(0)),
    "gain-equal": (("direct",), ORIGINAL, Fraction(3, 10)),
}
CASES.update({case: (187, 188, 189) for case in REVIEWS})


@dataclass(frozen=True)
class Gain:
    low: int
    high: int
    worst: frozenset[str]
    best: frozenset[str]


@dataclass(frozen=True)
class Review:
    low: Fraction
    high: Fraction
    action: str


def review(policy, baseline, proposed, threshold):
    if policy.gain_review is None:
        raise ValueError("需要 LAB-189")
    groups = tuple((count, compare(policy, attempts, baseline, proposed))
                   for count, attempts in HISTORY)
    result = policy.gain_review(groups, threshold)
    if result.action not in ("switch", "keep", "inspect"):
        raise ValueError("未知评估建议")
    return (f"mean=[{result.low},{result.high}] threshold={threshold}",
            f"recommend={result.action}")


def compare(policy, attempts, baseline, proposed):
    possible = states(policy, attempts)
    if not possible:
        raise ValueError("日志不完整，无法比较")
    if policy.paired_gain is None:
        raise ValueError("需要 LAB-188")
    costs = {r.name: r.cost for r in ROUTES}
    gain = policy.paired_gain(possible, baseline, proposed, costs, 5)
    if gain.low > gain.high or gain.worst not in possible or gain.best not in possible:
        raise ValueError("收益区间或对应的在线集合无效")
    return gain


def states(policy, attempts):
    if policy.compatible_states is None:
        raise ValueError("需要 LAB-187")
    return policy.compatible_states(ALL, ORIGINAL, attempts)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "partial-demo":
        return (f"tools={','.join(sorted(ALL))} plan={' -> '.join(ORIGINAL)}",
                *(f"x{count} " + " ".join(f"{a.name}={'ok' if a.success else 'timeout'}"
                                         for a in attempts) for count, attempts in HISTORY))
    if case in REVIEWS:
        return review(policy, *REVIEWS[case])
    if case in PAIRS:
        gain = compare(policy, *PAIRS[case])
        return (f"gain=[{gain.low},{gain.high}]",
                "worst=" + (",".join(sorted(gain.worst)) or "none"),
                "best=" + (",".join(sorted(gain.best)) or "none"))
    possible = states(policy, TRACES[case])
    return tuple("online=" + (",".join(sorted(row)) or "none") for row in possible) or ("invalid",)
