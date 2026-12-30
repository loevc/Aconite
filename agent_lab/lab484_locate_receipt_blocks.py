"""LAB-484 请求跨越多个归档块，怎样避免扫描整份索引？

size 为索引项数。lookup(i) 按从 0 开始的下标读取一项，返回
(块名, 首版本, 记录数, 校验值)。每块记录数为正，版本连续。
索引按首版本严格递增，块间不重叠，但允许缺口。查询期间索引不变。
每次 lookup 都可能涉及磁盘读取，本题只规划，不读取块正文。

请求为正整数闭区间 [first, last]，first <= last。完整覆盖时返回
按版本升序排列的 (块名, 首版本, 记录数, 校验值, 取自, 取至) 元组。
每项保留整块元数据，最后两个字段才是本块应交付的闭区间。
缺少任何请求版本都返回 None，不能返回部分计划。区间外的缺口无影响。

同一下标至多查询一次，不得越界。总读取次数不得超过
size.bit_length() + k + 1，k 为与请求相交的块数。索引可能很大，
不能枚举版本或构造完整索引。无需完成 LAB-483。

提示　类比 Java 的有序索引。若 first 落在块中间，比较它与块末版本
能排除哪一侧？再考虑怎样复用定位阶段读过的元数据。
复盘　如果读取正文前索引发生替换，怎样避免混用两个版本的块？
"""

from collections.abc import Callable

HOOK = "locate_receipt_blocks"
Meta = tuple[str, int, int, int]
Slice = tuple[str, int, int, int, int, int]


def solve(size: int, lookup: Callable[[int], Meta], first: int,
          last: int) -> tuple[Slice, ...] | None:
    raise NotImplementedError("TODO LAB-484")


def check():
    def run(size, entry, first, last, k, expected):
        seen = set()

        def lookup(i):
            assert 0 <= i < size and i not in seen, i
            seen.add(i)
            assert len(seen) <= size.bit_length() + k + 1
            return entry(i)

        assert solve(size, lookup, first, last) == expected

    rows = (("z", 3, 2, 11), ("a", 5, 4, 12), ("t", 9, 1, 13), ("d", 12, 3, 14))
    run(0, rows.__getitem__, 1, 1, 0, None)
    run(4, rows.__getitem__, 4, 9, 3, (
        (*rows[0], 4, 4), (*rows[1], 5, 8), (*rows[2], 9, 9)))
    run(4, rows.__getitem__, 6, 7, 1, ((*rows[1], 6, 7),))
    run(4, rows.__getitem__, 12, 14, 1, ((*rows[3], 12, 14),))
    for first, last, k in ((2, 3, 1), (8, 12, 3), (10, 11, 0), (14, 15, 1), (16, 17, 0)):
        run(4, rows.__getitem__, first, last, k, None)

    def entry(i):
        return str(i), 10 * i + 1, 10, i % 256

    i = 817_234_569
    v = 10 * i
    run(10**9, entry, v + 9, v + 11, 2, (
        (*entry(i), v + 9, v + 10), (*entry(i + 1), v + 11, v + 11)))
