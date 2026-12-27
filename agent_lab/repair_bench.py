"""离线比较引用纠错策略。一次试验记录一张工单的一次固定回放。"""

from dataclasses import dataclass, replace
from fractions import Fraction

from .runtime import Policies


@dataclass(frozen=True)
class Trial:
    ticket: str
    replay: int
    snapshot: str
    published: bool
    requests: int


Pair = tuple[Trial, Trial]
BASE = (Trial("b", 1, "bad-offset", False, 1), Trial("a", 1, "missing", False, 1),
        Trial("a", 2, "missing-alt", False, 1), Trial("c", 1, "clean", True, 0))
NEXT = (BASE[3], replace(BASE[2], published=True, requests=2),
        replace(BASE[0], requests=2), replace(BASE[1], published=True, requests=2))
RUNS = {
    "trials-shuffled": (BASE, NEXT),
    "trials-repeat": (BASE + BASE[:1], NEXT + NEXT[-1:]),
    "trials-clash": (BASE, NEXT + (replace(NEXT[0], requests=1),)),
    "trials-missing": (BASE, NEXT[1:]),
    "trials-drift": (BASE, (replace(NEXT[0], snapshot="new"), *NEXT[1:])),
}
CASES = {key: (246,) for key in RUNS}
CASES["trials-demo"] = ()


@dataclass(frozen=True)
class Delta:
    published: Fraction
    requests: Fraction


@dataclass(frozen=True)
class Effect:
    by_replay: Delta
    by_ticket: Delta
    tickets: tuple[tuple[str, Delta], ...]


REGRESS = (replace(NEXT[0], published=False), *NEXT[1:])
COMPARISONS = {
    "effect-mixed": (BASE, NEXT),
    "effect-regress": (BASE, REGRESS),
    "effect-reverse": (NEXT, BASE),
    "effect-equal": (BASE, BASE),
}
CASES.update({key: (246, 247) for key in COMPARISONS})


def align(policy, baseline, candidate):
    if policy.pair_trials is None:
        raise ValueError("需要 LAB-246")
    return policy.pair_trials(baseline, candidate)


def compare(policy, baseline, candidate):
    if policy.replay_effect is None:
        raise ValueError("需要 LAB-247")
    return policy.replay_effect(align(policy, baseline, candidate))


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in COMPARISONS:
        effect = compare(policy, *COMPARISONS[case])
        rows = (("replay", effect.by_replay), ("ticket", effect.by_ticket), *effect.tickets)
        return tuple(f"{label} published={d.published} requests={d.requests}" for label, d in rows)
    if case == "trials-demo":
        return tuple(f"{label} {r.ticket}/{r.replay} snapshot={r.snapshot} published={r.published} calls={r.requests}"
                     for label, rows in (("base", BASE), ("next", NEXT)) for r in rows)
    pairs = align(policy, *RUNS[case])
    return tuple(f"{a.ticket}/{a.replay} published={a.published}->{b.published} calls={a.requests}->{b.requests}"
                 for a, b in pairs)
