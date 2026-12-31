"""LAB-602 重排后的引用散落在不同页，如何少读无关审计数据？

mapping 是已核验的 (旧行号, 新行号) 一次性流。旧行号严格递增，
新行号互异但可能乱序。行号和页号均从 0 开始，每页 size 行，
尾页也按整页计费。blocked 是禁止读取的页号流，乱序且可能重复。
只做离线规划，不读取载荷，无需完成 LAB-601。

最多发出 limit 个请求，每次可读一个闭区间内的连续整页，最多
width 页。请求互不重叠，必须覆盖每个新行号所在页，任何请求
都不得触及禁读页。size、width 为正整数，limit 为非负整数。

返回 (读取总页数, 按起始页升序的请求元组)，每个请求为
(首个页号, 末个页号)。先最小化总页数，再最小化请求数，再取
字典序最小的请求元组。空引用返回 (0, ())，无解返回 None。

行号和页号可达 10**15。两条流共 N 项，引用涉及 P 个不同页面，
K=min(limit, P)。目标时间 O(N log(N+1)+K*P²)，空间 O(N+K*P)。
提示　类比 Java 后端的分批预取。先按新页号去重排序，找出
不能跨越的间隙。考虑从后往前规划，记录每次读取的结束位置。
复盘　为什么每次尽量读满 width 页可能读入更多无关数据？
"""

from collections.abc import Iterable

HOOK = "plan_citation_pages"
Pair = tuple[int, int]


def solve(
    mapping: Iterable[Pair], size: int, width: int, limit: int, blocked: Iterable[int],
) -> tuple[int, tuple[Pair, ...]] | None:
    raise NotImplementedError("TODO LAB-602")


def check():
    def run(rows, size, width, limit, blocked, expected):
        assert solve(enumerate(rows), size, width, limit, iter(blocked)) == expected

    run((), 4, 2, 0, (0,), (0, ()))
    run((3,), 4, 1, 0, (), None)
    run((7, 0, 4, 3), 4, 2, 4, (), (2, ((0, 1),)))
    run((0, 2, 3), 1, 3, 2, (), (3, ((0, 0), (2, 3))))
    run((4, 0, 2), 1, 3, 2, (), (4, ((0, 0), (2, 4))))
    run((4, 0, 2), 1, 3, 2, (9, 3, 3), (4, ((0, 2), (4, 4))))
    run((4, 0, 2), 1, 3, 2, (1, 3), None)
    run((4, 0, 2), 1, 2, 2, (), None)
    run((4, 0, 2), 1, 3, 3, (2,), None)
    run((0, 1, 2), 1, 2, 3, (), (3, ((0, 0), (1, 2))))
    n = 10**15
    run((n, 0), 1, n + 1, 2, (n - 1,), (2, ((0, 0), (n, n))))
