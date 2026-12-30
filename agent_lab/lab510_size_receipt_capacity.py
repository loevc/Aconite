"""LAB-510 如何向 Agent 证明更小的迁移容量不能满足风险上限？

histogram 是按迁移张数升序排列的 (迁移张数, 可行分布数) 元组，
张数非负，分布数为正。空表表示统计无解，返回 None。无需完成
LAB-509。容量 c 是非负整数，只有实际迁移张数严格大于 c 才算超限。

这是模拟假设。每份可行分布的相对权重可独立取 [1, ratio] 中任意值，
归一化后得到概率。ratio 是正整数，1 表示所有分布等可能。ratio 为
None 时允许任意概率分配，包括把全部概率集中在一份分布上。

选择能让最坏超限概率不超过 tolerance 的最小容量。tolerance 是
0 到 1 之间的 Fraction，含两端。返回 (容量, 该容量的最坏超限概率,
容量减一时的最坏超限概率)。两项概率均用 Fraction，容量为 0 时
第三项用 None。不要展开所有分布或枚举所有容量。

提示　类比 Go 服务容量评审。把方案分成超限和未超限两组，想想
怎样设置两组权重会让超限概率最大。哪些容量位置会改变分组？
复盘　为何给出当前容量的风险还不足以说明它是最小可行容量？
"""

from fractions import Fraction

HOOK = "size_receipt_capacity"


def solve(histogram: tuple[tuple[int, int], ...], ratio: int | None, tolerance: Fraction
          ) -> tuple[int, Fraction, Fraction | None] | None:
    raise NotImplementedError("TODO LAB-510")


def check():
    h = ((8, 336), (9, 448), (10, 56))
    assert solve((), 1, Fraction(1)) is None
    assert solve(h, 1, Fraction(1, 15)) == (9, Fraction(1, 15), Fraction(3, 5))
    assert solve(h, 3, Fraction(3, 17)) == (9, Fraction(3, 17), Fraction(9, 11))
    assert solve(h, 3, Fraction(1, 10)) == (10, Fraction(0), Fraction(3, 17))
    assert solve(h, None, Fraction(9, 10)) == (10, Fraction(0), Fraction(1))
    assert solve(h, None, Fraction(1)) == (0, Fraction(1), None)
    assert solve(((0, 5),), 2, Fraction(0)) == (0, Fraction(0), None)
    assert solve(((0, 2), (5, 1)), 2, Fraction(1, 2)) == (0, Fraction(1, 2), None)
    huge = 10**80
    result = solve(((0, huge), (10**12, huge + 1)), 1, Fraction(1, 2))
    assert result == (10**12, Fraction(0), Fraction(huge + 1, 2 * huge + 1))
    assert all(isinstance(p, Fraction) for p in result[1:])
