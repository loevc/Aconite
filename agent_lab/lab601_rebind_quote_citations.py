"""LAB-601 审计导出顺序变了，旧报告中的引用还能指向同一份证据吗？

original 和 exported 是两条一次性审计流。每行是 (来源名,
(尝试号, 旧版本, (幂等键, 下标), 动作, 回执))。回执为
(下标, 增量或无解 None) 或 None。字段类型可信，允许重复投递。
只有全部行连同各自出现次数都相同时，才允许复用旧报告。
来源也是行的一部分。未引用行的变化也会使原核验结果失效。

citations 是旧报告中从 0 开始的整数行号元组，必须严格递增
且全部有效，否则抛 ValueError，优先于导出内容不匹配。若仅有
顺序变化或完全相同，返回 (旧行号, 新行号) 对组成的元组，
保持旧引用顺序。完全相同的行按各自出现次序一一配对，第 k 次
出现对应第 k 次出现。这是稳定的展示约定，不能推断投递身份。
内容或次数变化返回 None，空引用也要核对全量。禁止输出原始行。

无需完成 LAB-600。两条流共 N 行，K 个引用，期望时间和空间
O(N+K)。提示　类比 Go 服务对两份导出做多重集核对。处理旧行
时，想想哪些信息能同时表达行内容和它在重复记录中的位置。
复盘　重新按新行号挑选最短证明，为什么可能换掉原先的来源？
"""

from collections.abc import Iterable

HOOK = "rebind_quote_citations"
Attempt = tuple[str, int, tuple[str, int], str, tuple[int, int | None] | None]
Report = tuple[str, Attempt]


def solve(
    original: Iterable[Report], exported: Iterable[Report], citations: tuple[int, ...],
) -> tuple[tuple[int, int], ...] | None:
    raise NotImplementedError("TODO LAB-601")


def check():
    a = ("a", 8, ("job-7", 4), "append", (4, None))
    x, y = ("x", a), ("y", a)
    z = ("z", ("b", 9, ("job-8", 3), "retry", None))
    rows = (x, y, x, z, x)
    moved = (z, x, x, x, y)

    def run(new, ids):
        return solve(iter(rows), iter(new), ids)

    assert solve(iter(()), iter(()), ()) == ()
    assert run(rows, (0, 4)) == ((0, 0), (4, 4))
    assert run(moved, (1, 2, 3)) == ((1, 4), (2, 2), (3, 0))
    assert run(moved, (2, 4)) == ((2, 2), (4, 3))
    assert run(moved, ()) == ()
    assert run((x, y, x, z, y), (0, 1)) is None
    assert run((*moved, x), ()) is None
    assert run(rows[:-1], (0, 1)) is None
    assert run((x, y, x, ("w", z[1]), x), (0, 1)) is None
    assert run((x, y, x, z, ("x", (*a[:-1], (4, 0)))), (0, 1)) is None
    for ids in ((-1,), (5,), (1, 1), (3, 2)):
        try:
            run((), ids)
        except ValueError:
            continue
        raise AssertionError(f"非法引用应优先报错 {ids}")
