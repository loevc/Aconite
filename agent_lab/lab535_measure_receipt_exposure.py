"""LAB-535 报告应暂停时仍有页面展示，怎样量化读者受到的影响？

lapses 是按时间升序排列、互不重叠的暂停区间元组。views 是乱序的
一次性展示记录流，每条为 (读者编号, 开始, 结束)。所有区间左闭
右开，端点为非负整数，开始不晚于结束。无需完成 LAB-534。

只统计暂停期间的展示。同一读者同时打开多个页面、重连或重复上报
都只算一人。返回 (累计人时, 同时展示的读者人数峰值, 首次达到峰值
的时刻)。累计人时是每位读者受影响时长之和。无影响返回 (0, 0, None)。
相同时刻的开始和结束一起生效，不记录瞬间的中间峰值。

时间可达 10**15。总记录数为 n，目标时间 O(n log n)，避免逐时刻
模拟或逐个页面遍历所有暂停区间。提示　类比 Go 服务按用户维护
连接数，哪些计数变化会影响在线人数？复盘　页面先打开、报告后
暂停时，峰值最早会出现在哪个事件上？
"""

from collections.abc import Iterable

HOOK = "measure_receipt_exposure"
View = tuple[str, int, int]


def solve(
    lapses: tuple[tuple[int, int], ...], views: Iterable[View],
) -> tuple[int, int, int | None]:
    raise NotImplementedError("TODO LAB-535")


def check():
    empty = (0, 0, None)
    assert solve((), iter((("a", 0, 10),))) == empty
    assert solve(((2, 5),), iter(())) == empty
    assert solve(((2, 5),), iter((("a", 0, 2), ("b", 5, 7), ("c", 3, 3)))) == empty
    rows = (("a", 1, 6), ("a", 3, 8), ("a", 3, 8), ("b", 4, 6), ("c", 6, 9))
    assert solve(((2, 8),), reversed(rows)) == (10, 2, 4)
    assert solve(((2, 4), (6, 8)), iter(rows)) == (6, 2, 6)
    assert solve(((0, 4),), iter((("a", 0, 2), ("b", 2, 4)))) == (4, 1, 0)
    assert solve(((3, 5), (8, 9)), iter((("a", 0, 10), ("b", 1, 10)))) == (6, 2, 3)
    n = 10**15
    assert solve(((1, n),), iter((("a", 0, n), ("a", 2, 4)))) == (n - 1, 1, 1)
    pauses = tuple((2 * i, 2 * i + 1) for i in range(10000))
    assert solve(pauses, ((str(i), 0, 20000) for i in range(10000))) == (10**8, 10000, 0)
