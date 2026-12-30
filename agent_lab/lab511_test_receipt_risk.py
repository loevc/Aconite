"""LAB-511 独立回放中超限两次，足以质疑容量模型给出的风险上界吗？

capacity 和 risk 是事先固定的容量与模型超限概率上界。planned 为
预先选好的非空、互异回放编号元组。假设每次回放独立同分布，且
样本未参与容量选择。observations 是只能读取一次的乱序流，每项是
(回放编号, 实际迁移张数)。迁移量严格大于容量才算超限。

忽略计划外编号。计划内同号同值只算一次，异值抛 ValueError，即使
已收齐样本也要检查剩余记录。缺任何计划内回放时返回 None，不提前
下结论，也不把缺报当成未超限。

收齐后，令 n 为计划样本量，k 为实际超限次数。对“超限概率不超过
risk”做单侧精确二项检验。用参数 n 和 risk 的二项分布计算至少
k 次超限的概率 p。返回 (k, p, p <= alpha)，最后一项表示是否拒绝
上述假设。risk 在 [0, 1]，显著性水平 alpha 在 (0, 1)，均为 Fraction。
p 也用 Fraction，禁止浮点近似。无需完成 LAB-510。

提示　类比 Go 服务发布前的固定批次回放。先按编号核对样本，再用
math.comb 计算尾概率。复盘　未拒绝假设能否证明模型正确？若每次
新增一条记录就反复检验，原先约定的误报水平还适用吗？
"""

from collections.abc import Iterable
from fractions import Fraction

HOOK = "test_receipt_risk"


def solve(capacity: int, risk: Fraction, alpha: Fraction, planned: tuple[int, ...],
          observations: Iterable[tuple[int, int]]) -> tuple[int, Fraction, bool] | None:
    raise NotImplementedError("TODO LAB-511")


def check():
    plan = (3, 1, 2)
    sample = ((2, 10), (9, 15), (1, 9), (2, 10), (3, 11))
    risk, alpha = Fraction(1, 4), Fraction(5, 32)
    assert solve(9, risk, alpha, plan, iter(sample[:-1])) is None
    result = solve(9, risk, alpha, plan, iter(sample))
    assert result == (2, Fraction(5, 32), True) and isinstance(result[1], Fraction)
    assert solve(9, risk, alpha - Fraction(1, 10**40), plan, reversed(sample)) == (2, alpha, False)
    assert solve(11, Fraction(0), alpha, plan, iter(sample)) == (0, Fraction(1), False)
    assert solve(9, Fraction(0), alpha, plan, iter(sample)) == (2, Fraction(0), True)
    assert solve(9, Fraction(1), alpha, plan, iter(sample)) == (2, Fraction(1), False)
    assert solve(8, risk, alpha, plan, iter(sample)) == (3, Fraction(1, 64), True)
    try:
        solve(9, risk, alpha, plan, iter((*sample, (1, 8))))
    except ValueError:
        pass
    else:
        raise AssertionError("同号迁移量冲突，即使都未超限也要拒绝")
