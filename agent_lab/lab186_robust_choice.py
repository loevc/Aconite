"""LAB-186 选一份能应对多种故障分布的备用计划。

输入为已通过时间检查的候选。names 是固定顺序，bill 是全部尝试的总价，
forecasts 非空，每个元素对应一种可能的故障分布。各分布的出现概率未知。
总价不超过 budget 且每种分布成功率都至少为 floor 才合格。无解返回 None。
合格计划先最小化各分布中最高的期望费用，再最大化最低成功率，再最小化总价，
最后取 names 字典序最小者。原样返回选中的 Option，不修改输入。

提示：类比 Go 的服务容量评审。分别找出最贵的压力场景和最容易失败的压力场景。
复盘：若把两个机房的数据直接平均，哪个机房的问题会被掩盖？
"""

from fractions import Fraction

from .shared_outages import Forecast, Option

HOOK = "robust_choice"


def solve(options: tuple[Option, ...], budget: int, floor: Fraction) -> Option | None:
    raise NotImplementedError("TODO LAB-186")


def check():
    p = Fraction(9, 10)
    good = Forecast(p, Fraction(2))
    strong = Forecast(Fraction(1), Fraction(2))
    fragile = Option(("a",), 2, (strong, Forecast(Fraction(4, 5), Fraction(1))))
    pricey = Option(("b",), 4, (Forecast(p, Fraction(1)), Forecast(p, Fraction(5, 2))))
    safe = Option(("c",), 3, (good, good))
    extra = Option(("d",), 4, (strong, strong))
    cheap = Option(("e",), 3, (strong, strong))
    tie = Option(("f",), 3, (strong, strong))
    assert solve((), 5, p) is None
    assert solve((fragile, safe), 2, p) is None
    assert solve((fragile, pricey, safe), 4, p) is safe
    assert solve((safe, extra), 4, p) is extra
    assert solve((extra, tie, cheap), 4, p) is cheap
    assert solve((safe,), 3, p) is safe
