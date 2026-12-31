"""LAB-548 复查报价持续变化，能否继续沿用已经核验的费用证明？

costs 是每个证据编号的初始正整数复查费。plan 是无重复编号的
可行计划。proof 是一次性 (矛盾编号集合, 正 Fraction 份额) 流。
初始证明已确认计划费用最低，证据、计划与矛盾关系始终不变。
无需完成 LAB-547。

updates 逐批给出 (编号, 新费用) 元组序列，均为已知编号和正整数
绝对报价。同批重复编号以最后一项为准。每批生效后立即产出一次
状态，空批也要输出，不预读下一批，不修改输入，不输出初始状态。

任一编号承担的累计份额超过当前费用，输出 "invalid"。否则，全部
份额之和等于当前计划费用时输出 "optimal"，其余输出 "inconclusive"。
同一矛盾组的多笔份额都要累计。证明失效后仍处理调价，可能恢复。

提示　类比 Go 服务的增量统计，维护计划总费用与超额编号数量。
初始化后每批只处理报价涉及的编号，使用精确算术。复盘　为何
只记录一个“存在超额”的布尔值，难以判断一次涨价是否修复了证明？
"""

from collections.abc import Iterable, Iterator
from fractions import Fraction

HOOK = "reprice_peak_proof"
Entry = tuple[frozenset[int], Fraction]
Batch = tuple[tuple[int, int], ...]


def solve(
    costs: dict[int, int], plan: tuple[int, ...], proof: Iterable[Entry], updates: Iterable[Batch],
) -> Iterator[str]:
    raise NotImplementedError("TODO LAB-548")


def check():
    costs = {1: 2, 2: 3, 3: 2}
    a, b = frozenset({1, 2}), frozenset({2, 3})
    proof = ((a, Fraction(1)), (b, Fraction(3, 2)), (a, Fraction(1, 2)))
    changes = ((), ((1, 1), (3, 1)), ((1, 2),), ((3, 2), (2, 4)),
               ((2, 1), (2, 3)), ((2, 2),), (), ((2, 3),))
    assert list(solve(costs, (2,), iter(proof), iter(changes))) == [
        "optimal", "invalid", "invalid", "inconclusive",
        "optimal", "invalid", "invalid", "optimal",
    ]
    assert costs == {1: 2, 2: 3, 3: 2}
    assert list(solve({}, (), iter(()), iter(()))) == []
    tiny = Fraction(1, 10**30)
    precise = ((a, 1 + tiny), (b, 2 - tiny))
    assert list(solve(costs, (2,), iter(precise), iter((((1, 1),),)))) == ["invalid"]

    def batches():
        yield ((2, 5),)
        raise AssertionError("不得预读下一批")

    assert next(solve(costs, (2,), iter(proof), batches())) == "inconclusive"
    many = dict.fromkeys(range(20000), 1)
    updates = (((i, 2),) for i in many)
    assert list(solve(many, (), iter(()), updates)) == ["optimal"] * len(many)
