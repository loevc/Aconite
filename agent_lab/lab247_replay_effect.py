"""LAB-247 哪张工单从纠错策略中受益？

pairs 已通过 246。每对记录分别计算发布指示值（True 为 1）和请求次数的变化，
均取候选减基线。by_replay 为所有回放变化的算术平均。tickets 按工单编号字典序
返回 (工单号, 该工单所有回放的平均变化)。by_ticket 是所有工单平均变化的等权平均。
Delta 两个字段均须为 fractions.Fraction，不能经浮点数中转。空输入抛 ValueError。
输入只读。允许负数，发布变化为差值，不除以基线发布率。

提示：类比 SQL 的两层 GROUP BY，想清楚每一层的分母。
复盘：某张工单采了十次样，扩大的是业务覆盖面还是这张工单在回放中的占比？
"""

from fractions import Fraction as F

from .repair_bench import BASE, NEXT, Delta, Effect, Pair

HOOK = "replay_effect"


def solve(pairs: tuple[Pair, ...]) -> Effect:
    raise NotImplementedError("TODO LAB-247")


def check():
    pairs = ((BASE[0], NEXT[2]), (BASE[1], NEXT[3]), (BASE[2], NEXT[1]), (BASE[3], NEXT[0]))
    result = solve(pairs)
    assert result == Effect(Delta(F(1, 2), F(3, 4)), Delta(F(1, 3), F(2, 3)),
                            (("a", Delta(F(1), F(1))), ("b", Delta(F(0), F(1))), ("c", Delta(F(0), F(0)))))
    for d in (result.by_replay, result.by_ticket, *(d for _, d in result.tickets)):
        assert isinstance(d.published, F) and isinstance(d.requests, F)
    assert solve(tuple((b, a) for a, b in pairs)).by_ticket == Delta(F(-1, 3), F(-2, 3))
    mixed = ((BASE[1], NEXT[3]), (BASE[2], BASE[2]), (BASE[0], NEXT[2]))
    assert solve(mixed).by_ticket == Delta(F(1, 4), F(3, 4))
    try:
        solve(())
    except ValueError:
        return
    raise AssertionError("没有样本时不能报告零变化")
