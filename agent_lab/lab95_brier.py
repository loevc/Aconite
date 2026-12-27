"""LAB-95 · 用二分类 Brier 分数衡量 Agent 的概率预测误差。

每条输入是 (预测 storage 的概率, 是否确实为 storage)。真实值为真记 1，
否则为 0。对每条计算预测概率与真实值之差的平方，再对全部工单取算术平均。
返回 Fraction，分数越低越好。无样本返回 None。若任一概率不在 [0, 1]，
抛 ValueError。每条代表独立工单，不合并重复值，不把概率先转成二元判断。
提示　类比 Go 服务汇总延迟指标，注意分母是实际参加计分的工单数。
复盘　为什么一个猜错的 99% 预测比一个猜错的 51% 预测受罚更重？
"""

from fractions import Fraction

HOOK = "brier"


def solve(rows: tuple[tuple[Fraction, bool], ...]) -> Fraction | None:
    raise NotImplementedError("TODO LAB-95")


def check():
    f = Fraction
    assert solve(()) is None, "缺少标签不能报告零误差"
    assert solve(((f(1), True), (f(0), False))) == 0
    assert solve(((f(1), False), (f(0), True))) == 1
    sample = ((f(3, 4), True), (f(3, 4), False), (f(3, 4), True))
    value = solve(sample)
    assert isinstance(value, Fraction) and value == f(11, 48), "保留重复工单"
    assert solve(((f(1, 2), True),)) == f(1, 4)
    for invalid in (f(-1, 10), f(11, 10)):
        try:
            solve(sample + ((invalid, True),))
        except ValueError:
            continue
        raise AssertionError("概率越界")
