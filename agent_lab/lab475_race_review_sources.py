"""LAB-475 先通过复核的组合更贵，Agent 现在可以采用它吗？

items 是按 LAB-474 优先级排列的有限单次迭代器。每项为 (费用, 来源元组)，
同价时也以输入顺序为准。返回排在最前的通过项，全部失败或空流返回 None。
结论仅限输入流。window 为正整数，三个同步回调模拟并行工作，无需线程。

按读取顺序从 0 编号，读到一项立即 start(编号, 项)。每次等待前尽量
填满窗口。窗口从最早尚未返回的编号开始，宽度为 window，已返回的
乱序结果仍占其原位置。不能越过窗口预读，否则慢任务会导致缓存失控。
调用 receive(所有仍在运行的编号升序元组)，得到其中一个 (编号, 是否通过)。

一旦有通过项，不再读入新候选。每当当前最佳通过项变化，立即按编号
升序调用 cancel(编号)，撤销仍在运行且排在它后面的任务。已返回或
已撤销的任务不再参与等待。更早的候选都已失败时立刻返回最佳项。
回调不会抛异常，撤销立即生效。额外空间 O(window)，无需完成 LAB-474。

提示　类比 Java 的完成队列。区分实际运行数量和允许读取的编号范围。
记录当前最靠前的通过项，想想哪些未完成任务仍有机会改变答案。
复盘　若取消只代表发出请求，迟到结果和已产生的费用该怎样处理？
"""

from collections.abc import Callable, Iterator

HOOK = "race_review_sources"
Item = tuple[int, tuple[str, ...]]


def solve(items: Iterator[Item], window: int, start: Callable[[int, Item], None],
          receive: Callable[[tuple[int, ...]], tuple[int, bool]],
          cancel: Callable[[int], None]) -> Item | None:
    raise NotImplementedError("TODO LAB-475")


def check():
    rows = ((0, ()), (1, ("a",)), (1, ("b",)), (2, ("a", "b")), (3, ("c",)))

    def run(count, width, script, answer):
        events = iter(script)

        def expect(event):
            assert next(events, None) == event, event

        def stream():
            for i in range(count):
                expect(("read", i))
                yield rows[i]

        def start(i, item):
            expect(("start", i))
            assert item == rows[i]

        def receive(active):
            pending, i, ok = next(events)
            assert active == pending
            return i, ok

        result = solve(stream(), width, start, receive, lambda i: expect(("cancel", i)))
        assert result == answer and next(events, None) is None

    def launch(*indices):
        return [event for i in indices for event in (("read", i), ("start", i))]

    run(0, 2, [], None)
    run(5, 3, [*launch(0, 1, 2), ((0, 1, 2), 2, False), ((0, 1), 0, False),
               *launch(3), ((1, 3), 1, False), *launch(4), ((3, 4), 4, True),
               ((3,), 3, False)], rows[4])
    run(5, 4, [*launch(0, 1, 2, 3), ((0, 1, 2, 3), 3, True),
               ((0, 1, 2), 1, True), ("cancel", 2), ((0,), 0, False)], rows[1])
    run(5, 3, [*launch(0, 1, 2), ((0, 1, 2), 0, True),
               ("cancel", 1), ("cancel", 2)], rows[0])
    run(2, 4, [*launch(0, 1), ((0, 1), 1, False), ((0,), 0, False)], None)
    run(5, 1, [*launch(0), ((0,), 0, False), *launch(1), ((1,), 1, True)], rows[1])
