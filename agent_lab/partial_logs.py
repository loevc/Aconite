"""用首个成功即停止的历史日志，离线比较备用工具顺序。"""

from dataclasses import dataclass

from .runtime import Policies
from .shared_outages import ALL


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


def states(policy, attempts):
    if policy.compatible_states is None:
        raise ValueError("需要 LAB-187")
    return policy.compatible_states(ALL, ORIGINAL, attempts)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "partial-demo":
        return (f"tools={','.join(sorted(ALL))} plan={' -> '.join(ORIGINAL)}",
                *(f"x{count} " + " ".join(f"{a.name}={'ok' if a.success else 'timeout'}"
                                         for a in attempts) for count, attempts in HISTORY))
    possible = states(policy, TRACES[case])
    return tuple("online=" + (",".join(sorted(row)) or "none") for row in possible) or ("invalid",)
