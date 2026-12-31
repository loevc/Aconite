"""LAB-565 拼接器已经产出新行，最后一次读取却报冲突，能让 Agent 回放吗？

调用方已为本次拼接创建独立的内存暂存区。rows 是一次性迭代流，
产出 (全局位置, 压缩载荷)，也可能在任意时刻抛出异常。清单给出
预期位置区间 [start, stop)，0 <= start <= stop。单练无需完成前题。

逐行核对位置，必须为连续的内置 int。每行通过后立即 stage(位置,
载荷)，再读下一行。载荷原样传递。缺行、错位或多行时抛出
StageMismatch(下一个期望位置)，多行时该位置为 stop。禁止暂存
错误行。即使已收齐或区间为空，也必须确认流正常结束，才能调用
publish() 一次并返回新增条数。publish 原子发布，抛错表示未发布。

读取、校验、暂存或发布任一步失败，都要调用一次 discard() 清理
本轮暂存区，然后原样传播主异常。清理也失败时抛出 ExceptionGroup，
直接成员依次为原主异常与原清理异常。只考虑 Exception 及其子类。
不得重试或自行缓存整段，额外空间 O(1)。

提示　类比 Java try-with-resources，注意保留清理失败的诊断信息。
复盘　为什么收到最后一行与确认迭代器正常结束是两个不同的时刻？
"""

from collections.abc import Callable, Iterable

HOOK = "stage_peak_trials"
Payload = tuple[frozenset[int], frozenset[int], tuple[int, ...] | None] | int


class StageMismatch(ValueError):
    """新增行与清单不符。"""


def solve(
    start: int, stop: int, rows: Iterable[tuple[int, Payload]],
    stage: Callable[[int, Payload], None], publish: Callable[[], None], discard: Callable[[], None],
) -> int:
    raise NotImplementedError("TODO LAB-565")


def check():
    entry = (frozenset(), frozenset({1}), None)
    events = []
    primary = OSError("写入中断")
    cleanup = RuntimeError("清理中断")

    def run(rows, stop, fail=None, dirty=False):
        events.clear()

        def step(event):
            events.append(event)
            if event == fail:
                raise primary
            if event == "discard" and dirty:
                raise cleanup

        return solve(1, stop, iter(rows), lambda i, p: step((i, p)),
                     lambda: step("publish"), lambda: step("discard"))

    def stream():
        yield 1, entry
        assert events == [(1, entry)]
        yield 2, 0
        assert events == [(1, entry), (2, 0)]
        events.append("end")

    assert run(stream(), 3) == 2
    assert events == [(1, entry), (2, 0), "end", "publish"]
    assert run([], 1) == 0 and events == ["publish"]
    for rows, stop, expected in (([], 2, 1), ([(True, 0)], 2, 1), ([(1, 0)], 1, 1),
                                 ([(1, 0), (3, 0)], 3, 2), ([(1, 0), (2, 0)], 2, 2)):
        try:
            run(rows, stop)
        except StageMismatch as exc:
            assert exc.args == (expected,)
            assert events == [(1, 0)] * (expected - 1) + ["discard"]
        else:
            raise AssertionError("清单不符不得发布")

    def late():
        yield 1, 0
        raise primary

    for rows, fail, expected in ((late(), None, [(1, 0)]),
                                 ([(1, 0)], (1, 0), [(1, 0)]),
                                 ([(1, 0)], "publish", [(1, 0), "publish"])):
        try:
            run(rows, 2, fail)
        except OSError as exc:
            assert exc is primary and events == expected + ["discard"]
        else:
            raise AssertionError("必须传播主异常")
    try:
        run(late(), 2, dirty=True)
    except ExceptionGroup as exc:
        assert exc.exceptions == (primary, cleanup)
        assert events == [(1, 0), "discard"]
    else:
        raise AssertionError("必须同时保留两次失败")
