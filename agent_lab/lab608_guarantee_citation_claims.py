"""LAB-608 保底分大于零，能承诺哪条结论一定有材料可核验？

pending 是 (票号, 页号, 受影响的旧行号元组) 流，每个页号和
旧行号各出现一次，票号可重复。selected 是从中选出的页号元组。
未在 pending 中出现的行已就绪。未选页始终不可用。至多一个
票号故障，届时该票号所有已选页都不可用，其他已选页正常。

claims 按报告顺序给出各结论的备选证据组。每组是旧行号元组，
组内所有行都可用才算齐备，有任一组齐备就能核验这条结论。
允许故障发生后改用其他组。每组非空，没有备选组的结论无法
核验。两条流各只能读一次。无需完成 LAB-607，不实际读页。

按输入顺序返回 (状态, 反例票号) 对组成的元组。即使全成功也
无法核验记 ("blocked", None)。任何允许情况都能核验记
("guaranteed", None)。其余记 ("conditional", 票号)，取单独
故障就能阻断该结论的字典序最小票号。这里只判断材料可用性。

输入总长度 N 包含所有组及行号。目标期望时间和空间 O(N+1)，
避免为每个票号重扫全部结论。提示　类比 Go 服务的多条备用
读取路径。先排除依赖未选页的组，再观察哪些票号出现在每一条
可行路径中。复盘　若同组两行来自同一票号，如何避免重复计数？
"""

from collections.abc import Iterable

HOOK = "guarantee_citation_claims"
Missing = tuple[str, int, tuple[int, ...]]
Options = tuple[tuple[int, ...], ...]


def solve(
    pending: Iterable[Missing], selected: tuple[int, ...], claims: Iterable[Options],
) -> tuple[tuple[str, str | None], ...]:
    raise NotImplementedError("TODO LAB-608")


def check():
    pages = (("z", 1, (0, 3)), ("z", 4, (1,)), ("b", 8, (2,)), ("a", 9, (4,)))
    yes, no = ("guaranteed", None), ("blocked", None)
    z, b = ("conditional", "z"), ("conditional", "b")

    def run(selected, claims, expected):
        assert solve(iter(pages), selected, iter(claims)) == expected

    run((), (), ())
    run((), ((), ((0,),), ((7,),)), (no, no, yes))
    run((1, 4, 8), (((0,), (1,)), ((0,), (2,)), ((0, 2),), ((2,), (7,))),
        (z, yes, b, yes))
    run((1, 8), (((0, 3), (2,)), ((0, 1), (2,)), ((4,), (1,)), ((0, 2), (3, 7))),
        (yes, b, no, z))
    run((1, 8, 9), (((0, 2), (2, 4), (0, 4)), ((0, 4, 2), (4, 2))),
        (yes, ("conditional", "a")))
