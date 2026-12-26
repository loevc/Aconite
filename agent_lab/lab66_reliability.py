"""LAB-66 · 有机会答对和稳定答对，差多少？

从 outcomes 的 n 个下标里等概率、无放回选 k 个。返回两个 Fraction，
依次表示至少一次通过和全部通过的概率。重复结果仍是独立的样本位置。
若 k 不在 1 到 n 之间抛 ValueError。不要枚举所有组合或使用随机模拟。
提示　先在纸上列出两个通过、两个失败时的所有二元组。再看 math.comb。
复盘　用户只能得到一次结果时，把多次中最好的一次作为质量指标会遗漏什么？
"""

from fractions import Fraction

HOOK = "reliability"


def solve(outcomes: tuple[bool, ...], k: int) -> tuple[Fraction, Fraction]:
    raise NotImplementedError("TODO LAB-66")


def check():
    sample = (True, False, False, True)
    rates = solve(sample, 2)
    assert rates == (Fraction(5, 6), Fraction(1, 6)), "等概率下标组合"
    assert all(isinstance(p, Fraction) for p in rates), "使用精确分数"
    assert solve(sample, 1) == (Fraction(1, 2),) * 2
    assert solve(sample, 4) == (1, 0)
    assert solve((True,) * 5, 4) == (1, 1)
    assert solve((False,) * 3, 2) == (0, 0)
    assert solve((False,) * 9 + (True,), 3) == (Fraction(3, 10), 0)
    for rows, k in (((), 1), (sample, 0), (sample, -1), (sample, 5)):
        try:
            solve(rows, k)
        except ValueError:
            continue
        raise AssertionError("非法抽样数应被拒绝")
