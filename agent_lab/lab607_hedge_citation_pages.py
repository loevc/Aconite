"""LAB-607 同一票号下的页面会一起失败，怎样保障最低核验收益？

pending 按页号严格升序给出 (票号, 页号, 受影响的旧行号元组)。
每个旧行号只属于一页，同票号可以对应多页。claims 按报告顺序
给出 (正整数权重, 所需旧行号元组)。两条流各只能读一次。未在
pending 出现的引用已经就绪，不受故障影响。无需完成 LAB-606。

一次选定至多 budget 页，每页花费一个名额。至多一个票号故障，
该票号下选中的所有页均补读失败，其余选中页成功。不能临时改选。
每条结论只在所有引用都就绪时计入权重。不同结论独立计分。
只做离线规划，得分衡量可核验材料的价值。

返回 (保底分, 全成功分, 所选页号升序元组, 最坏票号)。保底分
取所有允许情况中的最低分。依次最大化保底分、最大化全成功分、
最小化页数、选择字典序最小的页号元组。最坏票号只从所选页
对应票号中取，单独故障使得分最低，平局取字典序最小的票号。
没选页时填 None。预算非负，页号可达 10**15。

P 个待补页，P<=18，含行号的输入总长度 N。目标时间
O(N+(P+1)*2**P)，空间 O(N+2**P)。提示　类比 Java 线程池
共享同一后端连接的故障。按票号准备页面掩码，想想各个成功
页面集合的分数怎样复用。复盘　若两页支撑同一条结论，直接
相加两次单页失败的损失会发生什么？
"""

from collections.abc import Iterable

HOOK = "hedge_citation_pages"
Missing = tuple[str, int, tuple[int, ...]]
Claim = tuple[int, tuple[int, ...]]


def solve(
    pending: Iterable[Missing], claims: Iterable[Claim], budget: int,
) -> tuple[int, int, tuple[int, ...], str | None]:
    raise NotImplementedError("TODO LAB-607")


def check():
    pages = (("a", 1, (0, 3)), ("a", 4, (1,)), ("b", 8, (2,)))
    claims = ((6, (0, 3)), (5, (1,)), (4, (2,)), (10, (0, 1)), (2, (9,)))

    def run(items, budget, expected, missing=pages):
        assert solve(iter(missing), iter(items), budget) == expected

    run((), 2, (0, 0, (), None))
    run(claims, 0, (2, 2, (), None))
    run(claims, 1, (2, 8, (1,), "a"))
    run(claims, 2, (6, 12, (1, 8), "a"))
    run(claims, 4, (6, 27, (1, 4, 8), "a"))
    run(claims, 3, (27, 27, (), None), ())
    run(((5, (0, 1)),), 3, (0, 5, (1, 4), "a"))
    run(((4, (0,)), (4, (1,)), (4, (2,))), 2, (4, 8, (1, 8), "a"))
    n = 10**15
    run(((8, (0, 2)),), 2, (0, 8, (2, n), "b"), (("z", 2, (0,)), ("b", n, (2,))))
