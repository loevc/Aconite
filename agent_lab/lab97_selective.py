"""LAB-97 · 复核可以降低自动判断的错误率，但减少了自动处理的工单。

每行是 (LAB-91 的动作名, 结案后是否确认为 storage)。动作取 storage、
quota 或 review。统计 Summary 的三项指标。coverage 是所有工单中自动判断
的比例，error 是自动判断中判错的比例，两者用 Fraction，分母为零时用 None。
total_loss 为全部工单实际损失之和。判断正确记零，误报 storage 记
false_storage，漏报 storage 记 missed_storage，review 均计固定复核成本。
提示　类比 Go 监控计数器，想清楚复核工单分别计入哪些分母。不要再乘预测概率。
复盘　如果只考核自动判断的错误率，会鼓励系统采取什么策略？
"""

from fractions import Fraction

from .calibration import Summary
from .uncertainty import Loss

HOOK = "selective"


def solve(rows: tuple[tuple[str, bool], ...], loss: Loss) -> Summary:
    raise NotImplementedError("TODO LAB-97")


def check():
    f = Fraction
    costs = Loss(7, 13, 2)
    assert solve((), costs) == Summary(None, None, 0)
    assert solve((("review", True), ("review", False)), costs) == Summary(f(0), None, 4)
    assert solve((("quota", True),), costs) == Summary(f(1), f(1), 13)
    assert solve((("storage", False),), costs) == Summary(f(1), f(1), 7)
    mixed = (("storage", True), ("quota", False), ("review", False), ("storage", False))
    result = solve(mixed, costs)
    assert result == Summary(f(3, 4), f(1, 3), 9), "复核成本与自动错误分母"
    assert isinstance(result.coverage, Fraction) and isinstance(result.error, Fraction)
