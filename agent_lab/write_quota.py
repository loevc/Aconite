"""只在内存里推演未来写入。每个候选方案都来自预录脚本。"""

from dataclasses import dataclass

from .runtime import Policies
from .risk_answers import SCOPE


@dataclass(frozen=True)
class Space:
    free: tuple[int, ...]
    quota: int


@dataclass(frozen=True)
class Choice:
    code: str
    writes: tuple[tuple[str, int], ...]


START = Space((2, 2, 3, 3), 4)
COPY = Choice("copy", (("a", 2), ("b", 2)))
SKIP = Choice("skip", ())
SPLIT = Choice("split", (("a", 1), ("d", 1), ("a", 1)))
PLANS = {
    "quota-copy": (START, COPY),
    "quota-split": (START, SPLIT),
    "quota-short": (Space(START.free, 3), COPY),
    "quota-overlap": (START, Choice("merge", (("a", 2), ("a", 1)))),
}
CASES = {case: (219,) for case in PLANS}
CASES["quota-demo"] = ()


def reserve(policy, space, choice):
    if policy.reserve_write is None:
        raise ValueError("需要 LAB-219")
    return policy.reserve_write(SCOPE, space, choice)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "quota-demo":
        return (f"volumes={SCOPE}", f"start={START}", f"choose one: {COPY} or {SKIP}")
    result = reserve(policy, *PLANS[case])
    return ("infeasible" if result is None else f"free={result.free} quota={result.quota}",)
