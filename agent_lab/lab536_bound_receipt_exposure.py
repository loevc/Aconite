"""LAB-536 页面关闭事件缺失，报告还能给出哪些可靠的影响范围？

rows 是一次性乱序记录流。每项为 (页面编号, 读者编号, 开始时刻,
最早结束, 最晚结束)。时间为非负整数，开始不晚于最早结束，最早
不晚于最晚。真实结束时刻可以取闭区间内任意整数。不同页面可以
独立取值。同一页面的多次上报约束同一个结束时刻，读者和开始必须
一致，所有约束必须同时成立。若矛盾，抛 ValueError 且不得调用统计器。

measure(lapses, views) 接收原样的暂停区间元组和 (读者, 开始, 结束)
记录流，按读者去重，统计左闭右开区间内的 (累计人时, 人数峰值,
首次峰值时刻)。按页面编号升序每页传一次，保留零时长页面。
分别按最早和最晚可行结束时刻调用统计器，顺序固定，空输入也调用
两次。返回 ((人时下界, 人时上界), (人数峰值下界, 人数峰值上界))。
单练自带模拟统计器，无需完成 LAB-535。

提示　类比 Go 中用 map 按页面汇总约束。复盘　延长展示是否可能
减少累计人时或人数峰值？首次达到峰值的时刻也有这种单调性吗？
"""

from collections.abc import Callable, Iterable

HOOK = "bound_receipt_exposure"
Row = tuple[int, str, int, int, int]
View = tuple[str, int, int]
Span = tuple[int, int]
Measure = Callable[[tuple[Span, ...], Iterable[View]], tuple[int, int, int | None]]


def solve(
    lapses: tuple[Span, ...], rows: Iterable[Row], measure: Measure,
) -> tuple[Span, Span]:
    raise NotImplementedError("TODO LAB-536")


def check():
    pauses = ((0, 10),)
    calls = []

    def measure(lapses, views):
        assert lapses == pauses
        calls.append(tuple(views))
        return next(results)

    rows = ((9, "a", 3, 4, 9), (2, "a", 0, 2, 5), (9, "a", 3, 5, 8),
            (4, "b", 6, 6, 10), (2, "a", 0, 1, 3), (9, "a", 3, 4, 9))
    results = iter(((4, 1, 0), (12, 2, 6)))
    assert solve(pauses, iter(rows), measure) == ((4, 12), (1, 2))
    assert calls == [(("a", 0, 2), ("b", 6, 6), ("a", 3, 5)),
                     (("a", 0, 3), ("b", 6, 10), ("a", 3, 8))]
    calls.clear()
    results = iter(((0, 0, None),) * 2)
    assert solve(pauses, iter(()), measure) == ((0, 0), (0, 0))
    assert calls == [(), ()]
    calls.clear()
    results = iter(((5, 1, 0),) * 2)
    touching = ((1, "a", 0, 3, 5), (1, "a", 0, 5, 8))
    assert solve(pauses, iter(touching), measure) == ((5, 5), (1, 1))
    assert calls == [(("a", 0, 5),)] * 2
    calls.clear()
    for bad in ((9, "b", 3, 5, 8), (9, "a", 2, 5, 8), (9, "a", 3, 9, 10)):
        try:
            solve(pauses, iter(rows + (bad,)), measure)
        except ValueError:
            assert not calls
        else:
            raise AssertionError("页面约束矛盾时必须拒绝统计")
