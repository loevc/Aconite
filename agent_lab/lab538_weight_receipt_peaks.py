"""LAB-538 压缩后只有四种组合，能给每种组合分配四分之一概率吗？

本题假设各页关闭时刻独立，且在各自闭区间内的每个整数上等概率。
这是练习假设，真实报告仅有时间范围时不能据此断言概率。
windows 按页面顺序给出 (最早关闭, 最晚关闭)，均为非负整数，
端点可达 10**15。无需完成 LAB-537。

samples 是乱序一次性流，元素为 (各页代表时刻元组, 首次峰值时刻)。
无影响的结果为 None。每页按观察状态划成连续整数段，各段用最小
时刻代表，直到下一代表之前，末段含最晚关闭。分段由上游提供，
以实际出现的代表为准。每种代表组合必须恰好出现一次。

返回 {首次峰值时刻: Fraction 概率}，保留 None，合并同一结果。
代表维数错误、越界、缺少任一页的最早关闭、重复组合、已知代表
之间的组合不全均抛 ValueError。零页时也应有一条空组合记录。
结果值已由统计器核验，不必重算。不要展开原始时间或缺失的组合。

提示　类比 Java 的 TreeMap，先确定每个键代表多少整数。复盘　
若一整段代表从所有样本中消失，仅凭组合数量还能发现吗？
"""

from collections.abc import Iterable
from fractions import Fraction

HOOK = "weight_receipt_peaks"
Sample = tuple[tuple[int, ...], int | None]


def solve(
    windows: tuple[tuple[int, int], ...], samples: Iterable[Sample],
) -> dict[int | None, Fraction]:
    raise NotImplementedError("TODO LAB-538")


def check():
    windows = ((1, 3), (5, 7))
    rows = (((1, 5), 0), ((3, 5), 2), ((1, 7), 6), ((3, 7), 2))
    result = solve(windows, reversed(rows))
    assert result == {0: Fraction(4, 9), 2: Fraction(1, 3), 6: Fraction(2, 9)}
    assert all(isinstance(p, Fraction) for p in result.values())
    assert solve((), iter((((), None),))) == {None: Fraction(1)}
    n = 10**15
    assert solve(((0, n),), iter((((0,), None), ((n,), n - 1)))) == {
        None: Fraction(n, n + 1), n - 1: Fraction(1, n + 1)}
    assert solve(((2, 2),), iter((((2,), 0),))) == {0: Fraction(1)}
    for bad in ((), rows[:-1], rows + rows[:1], rows[:-1] + rows[:1],
                (((2, 5), 0),), (((1,), 0),), rows + (((4, 5), 2),), (((0, 5), 0),)):
        try:
            solve(windows, iter(bad))
        except ValueError:
            continue
        raise AssertionError(f"未拒绝无效样本 {bad}")
