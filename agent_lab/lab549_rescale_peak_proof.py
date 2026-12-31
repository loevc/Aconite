"""LAB-549 调价后保留各矛盾组的相对份额，最多能证明多少复查费用？

costs 是调价后的正整数费用表。proof 是一次性 (非空矛盾编号集合,
正 Fraction 份额) 流。编号均已知，矛盾关系已核验且不变。同一组
可能分多笔上报。无需完成 LAB-547 或 LAB-548。

所有份额必须乘以同一个正系数，允许放大或缩小。每个编号承担的
缩放后份额总和不得超过其新费用。返回 (最大系数, 缩放后全部份额
之和, 承担份额恰好达到新费用的编号升序元组)。前两项使用 Fraction。
空证明没有最大系数，返回 None。不修改输入，不展开搜索其他计划。

提示　类比 Go 服务对多种资源同时限流，每条请求同时占用组内各
编号的额度，但计算总收益时只算一次。复盘　若等比调整后的下界
仍低于计划费用，重新分配各组份额是否可能得到更强的证明？
"""

from collections.abc import Iterable
from fractions import Fraction

HOOK = "rescale_peak_proof"
Entry = tuple[frozenset[int], Fraction]


def solve(
    costs: dict[int, int], proof: Iterable[Entry],
) -> tuple[Fraction, Fraction, tuple[int, ...]] | None:
    raise NotImplementedError("TODO LAB-549")


def check():
    f = Fraction
    a, b = frozenset({1, 2}), frozenset({2, 3})
    rows = ((a, f(1, 2)), (b, f(3, 2)), (a, f(1)))
    assert solve({1: 2}, iter(())) is None
    costs = {3: 2, 2: 4, 1: 2, 0: 1}
    answer = solve(costs, iter(rows))
    assert answer == (f(4, 3), f(4), (1, 2, 3))
    assert all(isinstance(value, Fraction) for value in answer[:2])
    assert costs == {3: 2, 2: 4, 1: 2, 0: 1}
    assert solve({1: 1, 2: 3, 3: 2}, reversed(rows)) == (f(2, 3), f(2), (1,))
    assert solve({1: 2, 2: 3, 3: 2}, iter(rows)) == (f(1), f(3), (2,))
    unequal = ((a, f(2)), (b, f(1)))
    assert solve({1: 1, 2: 3, 3: 1}, iter(unequal)) == (f(1, 2), f(3, 2), (1,))
    n = 10**30
    assert solve({1: n + 1, 2: n}, iter(((a, f(n)),))) == (f(1), f(n), (2,))
