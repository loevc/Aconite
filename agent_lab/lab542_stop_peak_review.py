"""LAB-542 报告声称目标概率恰好为某个分数，何时能停止补算？

plan 按补算顺序列出全部未确认的 (组合, 正整数权重)，组合互异。
hit 是已确认命中权重。总权重 total 包含已确认命中、已确认未命中
及整个计划，满足 0 <= hit <= hit + 计划权重和 <= total <= 20000，
total 为正。claim 是 [0, 1] 内的精确分数。无需完成 LAB-541。

每个组合的权重不可拆分，结果只能是整组命中或整组未命中，各组合
可以独立取任一结果。首次查询前和每次查询后，判断最终命中权重
除以 total 能否恰好等于 claim。若已不可能，立即返回 ("impossible",
已查次数)。若所有可能结果都等于 claim，返回 ("confirmed", 已查次数)。
否则，非负预算 budget 用尽时返回 ("pending", 已查次数)。

仍需取证时按计划顺序调用 probe(组合)，True 表示命中。不得预读，
异常原样传播。计划至多 500 项，不枚举所有结果组合。
提示　类比 Java BitSet，用位表示某个整数权重能否由剩余组合凑出。
复盘　为什么落在概率上下界之间的数也可能永远无法达到？
"""

from collections.abc import Callable
from fractions import Fraction
from unittest.mock import Mock

HOOK = "stop_peak_review"
Point = tuple[int, ...]


def solve(
    total: int, hit: int, plan: tuple[tuple[Point, int], ...], claim: Fraction,
    budget: int, probe: Callable[[Point], bool],
) -> tuple[str, int]:
    raise NotImplementedError("TODO LAB-542")


def check():
    plan = (((1,), 5), ((6,), 4), ((10,), 3))

    def run(hit, remaining, claim, budget, answers, status):
        probe = Mock(side_effect=answers)
        assert solve(12, hit, remaining, claim, budget, probe) == (status, len(answers))
        assert [c.args for c in probe.call_args_list] == [(p,) for p, _ in remaining[:len(answers)]]

    run(0, plan, Fraction(1, 7), 3, [], "impossible")
    run(0, plan, Fraction(1, 2), 0, [], "impossible")
    run(0, plan, Fraction(5, 12), 3, [False], "impossible")
    run(0, plan, Fraction(5, 12), 1, [True], "pending")
    run(5, plan[1:], Fraction(3, 4), 2, [True, False], "confirmed")
    run(5, plan[1:], Fraction(3, 4), 1, [False], "impossible")
    run(5, (), Fraction(5, 12), 0, [], "confirmed")
    run(0, plan, Fraction(0), 1, [True], "impossible")
    run(0, plan, Fraction(1), 0, [], "pending")
    many = tuple(((i,), 40) for i in range(500))
    assert solve(20000, 0, many, Fraction(9999, 20000), 0, Mock()) == ("impossible", 0)
    error = OSError("归档不可读")
    try:
        solve(12, 0, plan, Fraction(1), 3, Mock(side_effect=error))
    except OSError as exc:
        assert exc is error
    else:
        raise AssertionError("读取异常应原样传播")
