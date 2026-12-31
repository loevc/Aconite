"""LAB-537 全部页面最早或最晚关闭，能覆盖所有可能的首次峰值时刻吗？

审查小批量样本。lapses 是按时间升序、互不重叠的非空暂停区间
组成的元组，可以没有暂停。每个页面一行 (读者, 开始, 最早结束,
最晚结束)，满足开始 <= 最早结束 <= 最晚结束。结束时刻可独立取
闭区间内任意整数。所有时间均为非负整数，最大可达 10**15。

measure(lapses, views) 对左闭右开的展示区间按读者去重，仅统计
暂停期，返回 (累计人时, 人数峰值, 首次峰值时刻)。无影响时末项
为 None。views 按原页面顺序给出 (读者, 开始, 结束)。无需完成 LAB-535。

返回所有可达的首次峰值时刻组成的 frozenset，保留可能的 None。
只在暂停起点和暂停期间的页面开始时刻观察。某页的不同关闭时间
若在这些时刻的展示状态完全相同，就归为一类，以最早关闭时间
代表。对每种页面类别组合调用一次 measure，传入原样的 lapses。
空页面列表也有一种组合。样本至多 8 页，组合数不超过 4096。

提示　类比 Java 的 TreeSet，哪些整数端点会让观察时刻 t 从看不到
变为看得到？复盘　为何只有页面关闭、没有新页面打开或暂停开始
的时刻不可能首次达到正峰值？不要逐时刻枚举。
"""

from collections.abc import Callable, Iterable

HOOK = "possible_receipt_peaks"
Pauses = tuple[tuple[int, int], ...]
Page = tuple[str, int, int, int]
View = tuple[str, int, int]
Measure = Callable[[Pauses, Iterable[View]], tuple[int, int, int | None]]


def solve(lapses: Pauses, pages: tuple[Page, ...], measure: Measure) -> frozenset[int | None]:
    raise NotImplementedError("TODO LAB-537")


def check():
    def run(pauses, pages, fixtures, expected):
        remaining = fixtures.copy()

        def measure(actual, views):
            assert actual == pauses
            rows = tuple(views)
            assert tuple(row[:2] for row in rows) == tuple(page[:2] for page in pages)
            return remaining.pop(tuple(row[2] for row in rows))

        result = solve(pauses, pages, measure)
        assert not remaining and isinstance(result, frozenset) and result == expected

    run((), (), {(): (0, 0, None)}, {None})
    run((), (("a", 2, 3, 8),), {(3,): (0, 0, None)}, {None})
    run(((3, 5), (9, 12)), (("a", 1, 2, 10**15),),
        {(2,): (0, 0, None), (4,): (1, 1, 3), (10,): (3, 1, 3)}, {None, 3})
    run(((0, 3),), (("a", 1, 1, 2), ("b", 3, 3, 9)),
        {(1, 3): (0, 0, None), (2, 3): (1, 1, 1)}, {None, 1})
    pages = (("a", 0, 1, 3), ("b", 2, 3, 3), ("c", 4, 5, 7), ("d", 6, 7, 7))
    run(((0, 8),), pages, {(1, 3, 5, 7): (4, 1, 0), (3, 3, 5, 7): (6, 2, 2),
                           (1, 3, 7, 7): (6, 2, 6), (3, 3, 7, 7): (8, 2, 2)}, {0, 2, 6})
