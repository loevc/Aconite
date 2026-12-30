"""LAB-505 新旧清单里的分片号完全相同，账单的归属就没变吗？

old 和 new 各为只能读取一次的乱序路由清单，每项是 (批号, 分片号,
二进制前缀)。两版批号集合相同，每批每个 width 位键恰好匹配一条
规则。空前缀匹配所有键。输入已验证，无需完成 LAB-504。

只报告分片号改变的键。每项返回 (批号, 源分片, 目标分片, 前缀,
覆盖键数)。同批同一迁移方向用尽可能短的前缀精确覆盖，不能夹带
其他键。只要两个兄弟前缀的迁移方向相同，就合并为父前缀，直到
无法再合并。不同源或不同目标都不能合并。按批号升序、再按前缀
字典序返回元组。两版只是拆分规则但归属未变时返回空元组。

width 为正整数，可能达到 128，不要枚举键或逐对比较全部规则。
只计算计划，不执行迁移。提示　类比 Go 分区路由的变更审查。
将两版覆盖范围对齐，再观察哪些相邻区间能用一个前缀表达。
复盘　覆盖一半的键空间是否意味着要迁移一半的账单？
"""

from collections.abc import Iterable

HOOK = "diff_receipt_routes"
Route = tuple[int, int, str]
Move = tuple[int, int, int, str, int]


def solve(width: int, old: Iterable[Route], new: Iterable[Route]) -> tuple[Move, ...]:
    raise NotImplementedError("TODO LAB-505")


def check():
    assert solve(4, iter(()), iter(())) == ()
    old = ((8, 1, "0"), (3, 7, ""), (8, 2, "1"))
    split = ((8, 1, "01"), (8, 2, "1"), (8, 1, "00"), (3, 7, "1"), (3, 7, "0"))
    assert solve(4, iter(old), iter(split)) == ()
    new = ((8, 2, ""), (3, 9, "01"), (3, 9, "1"), (3, 9, "001"), (3, 9, "000"))
    assert solve(128, iter(split), iter(new)) == (
        (3, 7, 9, "", 2**128), (8, 1, 2, "0", 2**127))
    assert solve(4, reversed(new), reversed(split)) == (
        (3, 9, 7, "", 16), (8, 2, 1, "0", 8))
    middle = ((2, 1, "00"), (2, 2, "01"), (2, 2, "10"), (2, 1, "11"))
    assert solve(3, iter(((2, 1, ""),)), iter(middle)) == (
        (2, 1, 2, "01", 2), (2, 1, 2, "10", 2))
    halves = ((1, 5, "0"), (1, 6, "1"))
    assert solve(1, iter(halves), iter(((1, 0, ""),))) == (
        (1, 5, 0, "0", 1), (1, 6, 0, "1", 1))
    assert solve(1, iter(((1, 0, ""),)), iter(halves)) == (
        (1, 0, 5, "0", 1), (1, 0, 6, "1", 1))
