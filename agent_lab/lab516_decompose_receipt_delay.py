"""LAB-516 两类场景都更快了，为什么合并后的检出延迟反而上升？

old 和 new 分别是两次评估，行格式为 (场景名, 实验前权重, 指标)。
两边场景名唯一且集合相同，排列可能不同。权重为非负整数，每边
总权重为正。指标为 (提前误报概率, 检出概率, 未告警概率, 检出时
平均延迟, 平均回放次数)，各项用 Fraction，零检出时延迟为 None。

用传入的 mix(rows) 计算四次混合，每次传入按 old 场景顺序排列的
行元组。四次调用的权重与指标组合依次为旧权重旧指标、
旧权重新指标、新权重旧指标、新权重新指标。mix 返回 (混合指标,
检出场景占比)，只需读取混合指标中的检出延迟。无需完成 LAB-515。

从全旧到全新有两条路径，先切换指标再切换权重，或先切换权重再
切换指标。每一步的变化取切换后减切换前。对两条路径中切换指标
的变化取平均，得到指标贡献。权重贡献同理。返回 (总延迟变化,
指标贡献, 权重贡献)，三项均为 Fraction。四次中任一延迟未定义，
仍完成四次计算并返回 None。

提示　像 Java 服务做流量回放时一样，按场景名对齐数据。检查两项
贡献相加能否还原总变化。复盘　这种分解能否证明策略变更是原因？
"""

from collections.abc import Callable
from fractions import Fraction

HOOK = "decompose_receipt_delay"
Metrics = tuple[Fraction, Fraction, Fraction, Fraction | None, Fraction]
Row = tuple[str, int, Metrics]


def solve(old: tuple[Row, ...], new: tuple[Row, ...], mix: Callable
          ) -> tuple[Fraction, Fraction, Fraction] | None:
    raise NotImplementedError("TODO LAB-516")


def check():
    f = Fraction
    a = (f(0), f(1), f(0), f(2), f(2))
    b = (f(0), f(1), f(0), f(8), f(8))
    c = (f(0), f(1), f(0), f(3), f(3))
    old = (("z", 3, a), ("a", 1, b))
    new = (("a", 3, c), ("z", 1, a))
    calls = []

    def mix(rows):
        calls.append(rows)
        delay = next(delays)
        if delay is None:
            return silent, ()
        return (f(0), f(1), f(0), delay, delay), ()

    delays = iter((f(7, 2), f(9, 4), f(13, 2), f(11, 4)))
    result = solve(old, new, mix)
    assert calls == [old, (("z", 3, a), ("a", 1, c)),
                     (("z", 1, a), ("a", 3, b)), tuple(reversed(new))]
    assert result == (f(-3, 4), f(-5, 2), f(7, 4))
    assert all(isinstance(x, Fraction) for x in result)
    silent = (f(0), f(0), f(1), None, f(5))
    calls.clear()
    delays = iter((f(2), None, f(8), f(3)))
    assert solve((("z", 1, a), ("a", 0, b)), (("z", 0, silent), ("a", 1, c)), mix) is None
    assert len(calls) == 4
