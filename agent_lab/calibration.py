"""用结案记录回看 Agent 对 storage 的预测，所有工单均为教学样本。"""

from dataclasses import dataclass
from fractions import Fraction

from .runtime import Policies


@dataclass(frozen=True)
class Forecast:
    ticket: str
    at: int
    probability: Fraction


@dataclass(frozen=True)
class Closure:
    at: int
    storage: bool


FORECASTS = (
    Forecast("a", 1, Fraction(4, 5)),
    Forecast("b", 2, Fraction(4, 5)),
    Forecast("c", 3, Fraction(1, 5)),
    Forecast("d", 4, Fraction(1, 5)),
    Forecast("b", 6, Fraction(0)),
    Forecast("e", 7, Fraction(1)),
    Forecast("f", 8, Fraction(1, 2)),
)
CLOSED = {"a": Closure(3, True), "b": Closure(9, False), "c": Closure(5, False),
          "d": Closure(10, False), "e": Closure(7, True)}
CUTOFFS = {"cohort-early": 5, "cohort-late": 10}
CASES = {case: (94,) for case in CUTOFFS}
SCORES = {"score-day2": 2, "score-day5": 5, "score-day10": 10}
CUTOFFS.update(SCORES)
CASES.update({case: (94, 95) for case in SCORES})


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if policy.cohort is None:
        raise ValueError("需要 LAB-94")
    cutoff = CUTOFFS[case]
    indices = policy.cohort(FORECASTS, CLOSED.copy(), cutoff)
    if not isinstance(indices, tuple) or any(type(i) is not int or not 0 <= i < len(FORECASTS) for i in indices):
        raise ValueError("无效的预测下标")
    rows = tuple(FORECASTS[i] for i in indices)
    if len({r.ticket for r in rows}) != len(rows):
        raise ValueError("重复计分")
    for row in rows:
        closure = CLOSED.get(row.ticket)
        if closure is None or not row.at < closure.at <= cutoff:
            raise ValueError("预测或标签越过评测时间边界")
    trace = (f"cutoff={cutoff}", "tickets=" + ",".join(r.ticket for r in rows))
    if case in SCORES:
        if policy.brier is None:
            raise ValueError("需要 LAB-95")
        observations = tuple((r.probability, CLOSED[r.ticket].storage) for r in rows)
        baseline = tuple((Fraction(1, 2), actual) for _, actual in observations)
        for label, sample in (("agent", observations), ("baseline", baseline)):
            score = policy.brier(sample)
            if not sample and score is None:
                trace += (f"{label}=unscored",)
            elif sample and isinstance(score, Fraction) and 0 <= score <= 1:
                trace += (f"{label}={score}",)
            else:
                raise ValueError("无效的 Brier 分数")
    return trace
