"""LAB-92 · 下一次测量值不值得购买？

current 是立刻做最佳决策的期望损失，price 是补查一次的固定成本，单位相同。
branches 每项是 (该结果出现的概率, 看到该结果后最佳决策的条件期望损失)。
概率非负且总和应精确为 1，否则抛 ValueError。损失和费用已保证非负。
仅当先补查再决策的总期望损失严格更低时返回 True，平局不查。使用精确分数。
提示　类比 Go 请求扇出的费用估算，这里每次只会走一个分支，探测费只付一次。
复盘　为什么事后看到没有改变诊断，不能据此认定事前决定补查是错误的？
"""

from fractions import Fraction

HOOK = "worth"


def solve(current: Fraction, price: int, branches: tuple[tuple[Fraction, Fraction], ...]) -> bool:
    raise NotImplementedError("TODO LAB-92")


def check():
    f = Fraction
    rows = ((f(3, 4), f(0)), (f(1, 4), f(4)))
    assert solve(f(3), 1, rows) is True, "不能简单平均"
    assert solve(f(2), 1, rows) is False, "收益刚好抵消成本"
    assert solve(f(2) + f(1, 10**20), 1, rows) is True
    assert solve(f(1), 2, ((f(1), f(0)),)) is False
    assert solve(f(1), 0, ((f(0), f(9)), (f(1), f(0)))) is True
    for bad in ((), rows[:1], rows + rows, ((f(-1), f(0)), (f(2), f(0)))):
        try:
            solve(f(3), 1, bad)
        except ValueError:
            continue
        raise AssertionError("非法概率分布")
