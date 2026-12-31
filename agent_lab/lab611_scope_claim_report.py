"""LAB-611 给定容错要求，怎样裁剪诊断报告而不留下悬空引用？

deps 按原报告顺序列出每条结论的前置编号元组。编号从 0 开始，
依赖无环，允许向后引用。risks 是同顺序的一次性流，已按 LAB-610
汇总自身及全部前置的风险，每项为 (最小故障票号元组, 原始来源编号)
或 None。空票号元组表示材料已缺，None 表示任意故障都无法阻断。
输入一致，所有编号合法。无需完成前题。

requested 是可能重复的一次性目标编号流。给定非负整数 budget，
只保留在任意至多 budget 张票失效时仍能核验的目标，以及这些目标
必需的所有直接和间接前置。被拒目标的专属前置、无关观察都不进入
报告。这里只筛选核验材料，不据此确认病因，也不输出报告正文。

返回 (保留行元组, 拒绝记录元组)。保留行按旧编号升序，每行是
(旧编号, 前置的新编号元组)，新编号从 0 连续分配，前置沿用原先的
引用顺序。拒绝记录为 (目标旧编号, 来源旧编号)，按目标首次请求
顺序去重。不要把拒绝原因中的编号改成新编号。

目标时间和空间 O(N+1)，N 是输入总长度。提示　类比 Java 对象
序列化，先标记从有效入口可达的对象，再为它们分配连续编号。
复盘　若从每个目标独立展开同一条长依赖链，代价会怎样变化？
"""

from collections.abc import Iterable

HOOK = "scope_claim_report"
Risk = tuple[tuple[str, ...], int] | None
Row = tuple[int, tuple[int, ...]]


def solve(
    deps: tuple[tuple[int, ...], ...], risks: Iterable[Risk], requested: Iterable[int], budget: int,
) -> tuple[tuple[Row, ...], tuple[tuple[int, int], ...]]:
    raise NotImplementedError("TODO LAB-611")


def check():
    assert solve((), iter(()), iter(()), 0) == ((), ())
    deps = ((4, 2), (3, 4), (5,), (6,), (), (), (), ())
    pair, single = (("d", "e"), 5), (("n",), 3)
    risks = (pair, single, pair, single, None, pair, None, ((), 7))

    def run(ids, budget):
        return solve(deps, iter(risks), iter(ids), budget)

    assert run((), 0) == ((), ())
    assert run((7, 1, 0, 1, 2, 7), 1) == (
        ((0, (2, 1)), (2, (3,)), (4, ()), (5, ())), ((7, 7), (1, 3)))
    assert run((1, 1), 0) == (((1, (1, 2)), (3, (3,)), (4, ()), (6, ())), ())
    assert run((0, 2, 7), 2) == ((), ((0, 5), (2, 5), (7, 7)))
    assert run((1, 4), 99) == (((4, ()),), ((1, 3),))
    chain = tuple((i + 1,) for i in range(2000)) + ((),)
    assert solve(chain, iter((None,) * len(chain)), iter((0,)), 0) == (tuple(enumerate(chain)), ())
