"""离线比较引用纠错策略。一次试验记录一张工单的一次固定回放。"""

from dataclasses import dataclass, replace
from fractions import Fraction

from .citation_repair import REPAIRS, repair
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


@dataclass(frozen=True)
class Sensitivity:
    overall: Fraction
    worst: Fraction
    omitted: tuple[str, ...]
    robust: bool


WIDE = tuple(replace(row, published=True) for row in NEXT)
PRICED = {
    "sensitivity-thin": (BASE, NEXT, Fraction(1, 4)),
    "sensitivity-wide": (BASE, WIDE, Fraction(1, 4)),
    "sensitivity-tie": (BASE, NEXT, Fraction(1, 2)),
    "sensitivity-cost": (BASE, WIDE, Fraction(1)),
}
CASES.update({key: (246, 247, 248) for key in PRICED})
CASES["sensitivity-loop"] = (242, 243, 244, 245, 246, 247, 248)
CASES["sensitivity-demo"] = ()
SCRIPTS = (("a", 1, "revise-twice"), ("b", 1, "revise-stuck"), ("c", 1, "revise-clean"),
           ("c", 2, "revise-local"), ("d", 1, "revise-reject"))


def replay(policy, budget):
    rows = []
    for ticket, number, name in SCRIPTS:
        draft, _, scripts = REPAIRS[name]
        outcomes = []
        repair(policy, draft, budget, scripts, observe=lambda ok, count: outcomes.append((ok, count)))
        if len(outcomes) != 1:
            raise ValueError("每次回放必须恰好有一个终态")
        rows.append(Trial(ticket, number, name, *outcomes[0]))
    return tuple(rows)


def evaluate(policy, baseline, candidate, price):
    if policy.repair_sensitivity is None:
        raise ValueError("需要 LAB-248")
    effect = compare(policy, baseline, candidate)
    result = policy.repair_sensitivity(effect.tickets, price)
    return (f"tickets={len(effect.tickets)} price={price} overall={result.overall}",
            f"worst={result.worst} omitted={','.join(result.omitted)} robust={result.robust}")


def align(policy, baseline, candidate):
    if policy.pair_trials is None:
        raise ValueError("需要 LAB-246")
    return policy.pair_trials(baseline, candidate)


def compare(policy, baseline, candidate):
    if policy.replay_effect is None:
        raise ValueError("需要 LAB-247")
    return policy.replay_effect(align(policy, baseline, candidate))


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "sensitivity-demo":
        return ("每次额外请求计 1/4 点，一次新增引用发布计 1 点。",
                "a 改善一次，多请求一次。b 没有改善，多请求一次。c 无变化。",
                "分别去掉 a、b、c，哪次剩下的平均净收益最低？")
    if case == "sensitivity-loop":
        return evaluate(policy, replay(policy, 1), replay(policy, 2), Fraction(1, 4))
    if case in PRICED:
        return evaluate(policy, *PRICED[case])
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
