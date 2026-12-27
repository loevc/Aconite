"""用结案记录回看 Agent 对 storage 的预测，所有工单均为教学样本。"""

from dataclasses import dataclass
from fractions import Fraction

from .runtime import Policies
from .uncertainty import DEFAULT, Loss, decision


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
GROUPS = {"bins-one": (5, 1), "bins-two": (5, 2), "bins-late": (10, 2)}
CUTOFFS.update({case: day for case, (day, _) in GROUPS.items()})
CASES.update({case: (94, 96) for case in GROUPS})
REVIEWS = {"review-standard": DEFAULT, "review-careful": Loss(20, 10, 3),
           "review-all": Loss(10, 10, 1)}
CUTOFFS.update({case: 10 for case in REVIEWS})
CASES.update({case: (91, 94, 97) for case in REVIEWS})


@dataclass(frozen=True)
class Summary:
    coverage: Fraction | None
    error: Fraction | None
    total_loss: int


@dataclass(frozen=True)
class Bin:
    index: int
    count: int
    predicted: Fraction
    observed: Fraction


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
    observations = tuple((r.probability, CLOSED[r.ticket].storage) for r in rows)
    if case in REVIEWS:
        if policy.selective is None:
            raise ValueError("需要 LAB-97")
        loss = REVIEWS[case]
        actions = tuple(decision(policy, p, loss)[0] for p, _ in observations)
        outcomes = tuple((action, truth) for action, (_, truth) in zip(actions, observations, strict=True))
        summary = policy.selective(outcomes, loss)
        if not isinstance(summary, Summary) or type(summary.total_loss) is not int or summary.total_loss < 0:
            raise ValueError("无效的损失汇总")
        for value, defined in ((summary.coverage, bool(actions)),
                               (summary.error, any(a != "review" for a in actions))):
            if defined and (not isinstance(value, Fraction) or not 0 <= value <= 1):
                raise ValueError("无效的评测比例")
            if not defined and value is not None:
                raise ValueError("分母为零时比例不可用")
        trace += ("actions=" + ",".join(actions),
                  f"coverage={summary.coverage} error={summary.error} loss={summary.total_loss}")
    if case in GROUPS:
        if policy.buckets is None:
            raise ValueError("需要 LAB-96")
        size = GROUPS[case][1]
        bins = policy.buckets(observations, size)
        if not isinstance(bins, tuple) or any(not isinstance(b, Bin) or b.count <= 0
                                              or not 0 <= b.index < size for b in bins):
            raise ValueError("无效概率分组")
        if sum(b.count for b in bins) != len(rows) or len({b.index for b in bins}) != len(bins):
            raise ValueError("分组重复或工单数量不符")
        trace += tuple(f"bin={b.index} n={b.count} predicted={b.predicted} observed={b.observed}" for b in bins)
        if rows:
            error = sum(b.count * abs(b.predicted - b.observed) for b in bins) / len(rows)
            trace += (f"weighted_gap={error}",)
    if case in SCORES:
        if policy.brier is None:
            raise ValueError("需要 LAB-95")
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
