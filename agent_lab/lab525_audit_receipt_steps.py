"""LAB-525 日志少了一条，独立执行计数能排除哪些解释？

长轨迹是计划，短轨迹少一条。span 是 LAB-524 给出的候选闭区间
(lo, hi)，按计划从 0 编号。仅考虑两种解释：全部执行但漏记一次，
或跳过区间内某一步且其余执行都已记录。无需完成 LAB-524。

samples 是短轨迹所属执行器的独立计数流，每项 (k, done) 表示
前 k 个计划步骤中实际执行了 done 步。k 是前缀长度，跳过也占一个
计划位置。计数从零开始，不重置。样本乱序、可重复、可能互相矛盾。
输入均为非负整数，lo <= hi，所有 k 都在计划长度以内。

返回 (仅漏记是否可能, 仍可能跳过的下标闭区间)。无可行跳步时
区间为 None。两种解释都不成立时返回 (False, None)，提示调查
计数或模型假设。无样本时保留全部可能。一次扫描，常数额外空间。

提示　类比 Go 中遍历切片 plan[:k]，下标 k 属于这次采样吗？
复盘　某次采样显示少执行一步，之后累计计数又追平，能否只信末次？
"""

from collections.abc import Iterable

HOOK = "audit_receipt_steps"
Span = tuple[int, int]


def solve(span: Span, samples: Iterable[tuple[int, int]]) -> tuple[bool, Span | None]:
    raise NotImplementedError("TODO LAB-525")


def check():
    span = (1, 4)
    assert solve(span, iter(())) == (True, span)
    assert solve(span, iter(((0, 0), (3, 3)))) == (True, (3, 4))
    assert solve(span, iter(((5, 5),))) == (True, None)
    assert solve(span, iter(((4, 3), (3, 3), (4, 3)))) == (False, (3, 3))
    assert solve(span, iter(((7, 6),))) == (False, span)
    assert solve((0, 0), iter(((1, 0),))) == (False, (0, 0))
    for rows in (((1, 0),), ((3, 2), (4, 4)), ((2, 2), (2, 1)), ((4, 2),), ((0, 1),)):
        assert solve(span, iter(rows)) == (False, None), rows
    n = 10**12
    assert solve((0, n), iter(((n, n), (n + 1, n)))) == (False, (n, n))
