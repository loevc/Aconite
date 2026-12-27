"""LAB-94 · 选择可以公平评测的首次预测。

forecasts 可能乱序，closed 按工单号给出唯一结案时间和真实标签。
只统计截止 cutoff 已结案的工单（含边界）。每单取严格早于结案时间的
最早预测，同一时刻有多条取输入中靠前的一条。没有合格预测就跳过。
返回选中记录在原输入中的下标元组，按下标升序。不得按预测准确程度挑样本。
提示　类比 Java 定时任务的分组查询，先分清事件时间和入参顺序。
复盘　如果容易判断的工单通常结案更快，较早的评测结果可能有什么偏差？
"""

from fractions import Fraction

from .calibration import Closure, Forecast

HOOK = "cohort"


def solve(forecasts: tuple[Forecast, ...], closed: dict[str, Closure],
          cutoff: int) -> tuple[int, ...]:
    raise NotImplementedError("TODO LAB-94")


def check():
    rows = tuple(Forecast(name, at, Fraction(i, 8)) for i, (name, at) in enumerate((
        ("a", 4), ("b", 1), ("a", 2), ("b", 1), ("c", 5), ("d", 3), ("e", 7))))
    closed = {"a": Closure(6, True), "b": Closure(5, False),
              "c": Closure(5, True), "e": Closure(6, True)}
    assert solve(rows, closed, 6) == (1, 2), "乱序、同刻、严格早于结案"
    assert solve(rows, closed, 5) == (1,), "截止日包含结案"
    assert solve(rows, closed, 4) == ()
    assert solve(rows, {}, 10) == ()
    assert solve((), closed, 6) == ()
