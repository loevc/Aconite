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

Waves = tuple[tuple[Choice, ...], ...]
Paths = dict[int, tuple[str, ...]]
TOP = Choice("top", (("d", 1),))
WAVES = {
    "reach-gap": ((SKIP, COPY),),
    "reach-required": ((COPY,),),
    "reach-blocked": ((COPY,), (SPLIT,)),
    "reach-mixed": ((SKIP, COPY, SPLIT), (SKIP, TOP)),
}
CASES.update({case: (219, 220) for case in WAVES})


def reserve(policy, space, choice):
    if policy.reserve_write is None:
        raise ValueError("需要 LAB-219")
    return policy.reserve_write(SCOPE, space, choice)


def paths(policy: Policies, waves: Waves) -> Paths:
    if policy.reachable_counts is None:
        raise ValueError("需要 LAB-220")
    return policy.reachable_counts(START, waves, lambda state, choice: reserve(policy, state, choice))


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in WAVES:
        results = paths(policy, WAVES[case])
        return tuple(f"full={k} path={'/'.join(path)}" for k, path in sorted(results.items())) or ("infeasible",)
    if case == "quota-demo":
        return (f"volumes={SCOPE}", f"start={START}", f"choose one: {COPY} or {SKIP}")
    result = reserve(policy, *PLANS[case])
    return ("infeasible" if result is None else f"free={result.free} quota={result.quota}",)
