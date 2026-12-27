"""LAB-195 逐批读取灰度结果，何时停止？

batches 是只能消费一次的迭代器，各批使用互不重复的工单。按顺序应用以下教学规则。
任何一个难度的新旧差值小于等于 -1/4，立即返回 rollback。
若总体差值至少 1/8 且各难度均未退步，记为一批达标。连续两批达标立即返回 expand。
其余情况（包括 None 表示样本不足）清零连续次数。耗尽仍未决定则返回 hold。
作出决定后禁止再读取下一批。只返回建议，不执行发布。

提示：类比 Go 中从 channel 接收事件。提前收集成列表会多消费哪些批次？
复盘：某一类工单明显退步时，即使总体向好，为什么也需要单独处理？
"""

from collections.abc import Iterator
from fractions import Fraction

from .rollout import Lift

HOOK = "rollout_gate"


def solve(batches: Iterator[Lift | None]) -> str:
    raise NotImplementedError("TODO LAB-195")


def check():
    good = Lift(Fraction(1, 8), (("a", Fraction(1, 4)), ("b", Fraction(0))))
    harm = Lift(Fraction(3, 8), (("a", Fraction(1)), ("b", Fraction(-1, 4))))
    mixed = Lift(Fraction(3, 16), (("a", Fraction(1, 2)), ("b", Fraction(-1, 8))))
    weak = Lift(Fraction(1, 16), (("a", Fraction(1, 8)), ("b", Fraction(0))))

    def guarded(*items):
        yield from items
        raise AssertionError("决定后仍读取了下一批")

    assert solve(iter(())) == "hold"
    assert solve(guarded(good, harm)) == "rollback"
    assert solve(guarded(good, good)) == "expand"
    for reset in (None, mixed, weak):
        assert solve(iter((good, reset, good))) == "hold"
        assert solve(guarded(good, reset, good, good)) == "expand"
