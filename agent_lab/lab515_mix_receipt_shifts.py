"""LAB-515 两个风险变化场景同样常见，成功检出的样本也各占一半吗？

每次回放实验只来自一个场景。rows 是只能遍历一次的记录流，每项为
(场景名, 非负整数权重, 指标元组)。场景名互异。权重表示实验开始前
各场景出现的相对频率，至少有一个正权重，否则抛 ValueError。

指标元组是 (提前误报概率, 检出概率, 全程未告警概率, 检出时平均延迟,
全部路径平均回放次数)。指标合法，均为 Fraction，唯有检出概率为零
时平均延迟为 None。无需完成 LAB-514。

返回 (混合指标元组, 检出样本中的场景占比元组)。混合指标沿用上述
五项定义。占比是给定“已成功检出”时各场景的条件概率，按输入顺序
返回 (场景名, 占比)，保留零占比项。整体无检出时平均延迟为 None，
占比元组为空。所有概率与平均值均使用 Fraction。

提示　类比 Go 服务汇总多个机房的监控。先估算每个机房贡献了多少
次成功检出，再考虑汇总延迟时的分母。复盘　零检出场景仍会影响
哪些指标？若只看成功检出的记录，会漏掉什么？
"""

from collections.abc import Iterable
from fractions import Fraction

HOOK = "mix_receipt_shifts"
Metrics = tuple[Fraction, Fraction, Fraction, Fraction | None, Fraction]
Row = tuple[str, int, Metrics]


def solve(rows: Iterable[Row]) -> tuple[Metrics, tuple[tuple[str, Fraction], ...]]:
    raise NotImplementedError("TODO LAB-515")


def check():
    f = Fraction
    a = (f(0), f(1, 4), f(3, 4), f(1), f(3))
    b = (f(1, 4), f(3, 4), f(0), f(3), f(4))
    silent = (f(0), f(0), f(1), None, f(5))
    rows = (("z", 3, a), ("quiet", 2, silent), ("a", 1, b), ("unused", 0, b))
    metrics, shares = solve(iter(rows))
    assert metrics == (f(1, 24), f(1, 4), f(17, 24), f(2), f(23, 6))
    assert shares == (("z", f(1, 2)), ("quiet", f(0)), ("a", f(1, 2)), ("unused", f(0)))
    assert all(isinstance(x, Fraction) for x in metrics)
    assert all(isinstance(p, Fraction) for _, p in shares)
    assert solve(iter((("x", 9, silent), ("y", 0, b)))) == (silent, ())
    huge = 10**80
    assert solve(iter((("x", huge, a), ("y", huge, b)))) == (
        (f(1, 8), f(1, 2), f(3, 8), f(5, 2), f(7, 2)), (("x", f(1, 4)), ("y", f(3, 4))))
    for invalid in ((), (("x", 0, a),), (("x", -1, a), ("y", 2, b))):
        try:
            solve(iter(invalid))
        except ValueError:
            continue
        raise AssertionError("权重必须非负且总和为正")
