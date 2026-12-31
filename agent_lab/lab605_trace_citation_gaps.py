"""LAB-605 分页请求还没收齐，哪些审计引用真的被阻塞？

mapping 是已核验的 (旧行号, 新行号) 流，旧行号严格升序，
新行号互异但可能乱序。行号、页号、页内偏移都从 0 开始，
每页 size 行。received 是按页号严格升序的 (页号, 页面引用)
流，不同页可能共用引用。gaps 是按首页升序且互不重叠的
(票号, 首页, 尾页) 缺页闭区间流。三条流各只能读一次。

三者来自同一导出快照，但拼接时可能拿错批次。若已收页落入
任何缺口，或某个新行号所在页既未收到也没有对应缺口，抛
ValueError。即使没有引用，也要检查已收与缺口有无交叠。
允许请求附带未引用的页。无需完成 LAB-604，只读元数据。

返回 (就绪, 待补)。就绪按旧行号升序列出 (旧行号, 新页号,
页内偏移, 页面引用)。待补按页号升序列出 (票号, 缺失页号,
受影响的旧行号升序元组)。两项外层均为元组。每个有引用的
缺页只列一次，无引用的缺页不列。就绪只表示可定位缓存。

size 为正，页号可达 10**15。共 N 条输入，时间 O(N log(N+1))，
空间 O(N)，禁止逐页展开缺口。提示　类比 Go 服务批量加载
关联数据，分别保留原请求顺序和按页聚合的索引。复盘　为什么
不能只凭相同的页面引用合并两页的行号？
"""

from collections.abc import Iterable

HOOK = "trace_citation_gaps"
Ready = tuple[int, int, int, str]
Missing = tuple[str, int, tuple[int, ...]]


def solve(
    mapping: Iterable[tuple[int, int]], size: int, received: Iterable[tuple[int, str]],
    gaps: Iterable[tuple[str, int, int]],
) -> tuple[tuple[Ready, ...], tuple[Missing, ...]]:
    raise NotImplementedError("TODO LAB-605")


def check():
    def run(rows, pages, gaps):
        return solve(iter(rows), 3, iter(pages), iter(gaps))

    assert run((), (), ()) == ((), ())
    pages = ((0, "p"), (4, "p"))
    gaps = (("a", 1, 2), ("b", 3, 3))
    rows = ((0, 14), (1, 10), (4, 0), (6, 7), (8, 9))
    assert run(rows, pages, gaps) == (
        ((0, 4, 2, "p"), (4, 0, 0, "p")),
        (("a", 2, (6,)), ("b", 3, (1, 8))))
    assert run(((2, 1),), pages, gaps) == (((2, 0, 1, "p"),), ())
    n = 10**15
    assert run(((0, 3*n), (2, 0)), (), (("t", 0, n),)) == (
        (), (("t", 0, (2,)), ("t", n, (0,))))
    for mapping, received, missing in (
        (rows, pages, gaps[:1]), ((), pages, (("a", 1, 4),)),
        (((0, 0),), pages, (("b", 3, 5),)), (((0, 3),), (), ()),
    ):
        try:
            run(mapping, received, missing)
        except ValueError:
            continue
        raise AssertionError("输入覆盖冲突或引用页无归属")
