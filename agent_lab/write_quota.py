"""只在内存里推演未来写入。每个候选方案都来自预录脚本。"""

from dataclasses import dataclass

from .runtime import Policies
from .risk_answers import ANSWERS, SCOPE, WORDS, Claim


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


@dataclass(frozen=True)
class Finding:
    answer: str
    supports: int | None
    refutes: int | None


QUESTIONS = {
    "sparse-one": ("reach-gap", Claim("exactly", 1)),
    "sparse-any": ("reach-gap", Claim("at_least", 1)),
    "sparse-limit": ("reach-gap", Claim("at_most", 2)),
    "sparse-required": ("reach-required", Claim("exactly", 2)),
    "sparse-blocked": ("reach-blocked", Claim("at_least", 0)),
}
CASES.update({case: (219, 220, 221) for case in QUESTIONS})


def reserve(policy, space, choice):
    if policy.reserve_write is None:
        raise ValueError("需要 LAB-219")
    return policy.reserve_write(SCOPE, space, choice)


def paths(policy: Policies, waves: Waves) -> Paths:
    if policy.reachable_counts is None:
        raise ValueError("需要 LAB-220")
    return policy.reachable_counts(START, waves, lambda state, choice: reserve(policy, state, choice))


def answer(policy: Policies, scenario: str, claim: Claim) -> tuple[str, ...]:
    if policy.explain_counts is None:
        raise ValueError("需要 LAB-221")
    waves = WAVES[scenario]
    results = paths(policy, waves)
    finding = policy.explain_counts(results.copy(), claim)
    labels = {**ANSWERS, "infeasible": "无可行计划"}
    if finding.answer not in labels:
        raise ValueError("未知结论")
    lines = [f"{WORDS[claim.relation]}写满 {claim.count} 个卷？{labels[finding.answer]}"]
    for label, k in (("支持", finding.supports), ("反驳", finding.refutes)):
        if k is None:
            continue
        if type(k) is not int or k not in results or len(results[k]) != len(waves):
            raise ValueError("缺少完整路径")
        state = START
        for wave, code in zip(waves, results[k]):
            choice = next((item for item in wave if item.code == code), None)
            if choice is None or (state := reserve(policy, state, choice)) is None:
                raise ValueError("路径无法重放")
        if state.free.count(0) != k:
            raise ValueError("路径与数量不符")
        lines.append(f"{label} {k} 个卷：{'/'.join(results[k])}")
    return tuple(lines)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in QUESTIONS:
        return answer(policy, *QUESTIONS[case])
    if case in WAVES:
        results = paths(policy, WAVES[case])
        return tuple(f"full={k} path={'/'.join(path)}" for k, path in sorted(results.items())) or ("infeasible",)
    if case == "quota-demo":
        return (f"volumes={SCOPE}", f"start={START}", f"choose one: {COPY} or {SKIP}")
    result = reserve(policy, *PLANS[case])
    return ("infeasible" if result is None else f"free={result.free} quota={result.quota}",)
