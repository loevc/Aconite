"""LAB-560 连续两次恢复搜索，怎样避免把历史写成 A、A、B、A、B、C？

history 是同一版本已提交的日志快照，每条记录依次为复查编号集合、
保留编号集合、冲突链（可行时为 None）。run(emit) 从头执行一次，
逐条同步提交本轮完整逻辑记录，包括已回放部分。它返回建议元组
或表示无解的 None，异常原样传播。单练无需完成前题。

调用 run 一次。按位置比对已有前缀，三个字段都必须一致，匹配时
不写入。前缀之后每条记录立即调用 append(从零开始的绝对位置,
记录)，即使内容与旧记录完全相同。append 原子写入，正常返回才
算成功。solve 返回 (run 的结果, 日志最终总条数)。

首处不符或正常返回时未走完旧前缀，抛出 HistoryConflict。run 或
append 的其他异常必须原样传播，即使前缀尚未走完。不得重试、
撤销已追加记录、修改快照或缓存整轮输出。额外空间 O(1)。

提示　类比 Go 消费者用日志偏移量识别重复投递。复盘　如果下一次
恢复仍使用上次启动时的快照，追加位置会发生什么变化？
"""

from collections.abc import Callable

HOOK = "extend_peak_history"
Record = tuple[frozenset[int], frozenset[int], tuple[int, ...] | None]
Advice = tuple[tuple[str, int], ...] | None
Run = Callable[[Callable[[Record], None]], Advice]


class HistoryConflict(ValueError):
    """本轮输出与已提交的记录不一致。"""


def solve(
    history: tuple[Record, ...], run: Run, append: Callable[[int, Record], None],
) -> tuple[Advice, int]:
    raise NotImplementedError("TODO LAB-560")


def check():
    x, y = frozenset({1}), frozenset({2})
    a, b = (x, y, (1, 2)), (y, x, None)
    writes = []

    def append(index, record):
        writes.append((index, record))

    def run(emit):
        emit(a)
        emit(b)
        assert not writes
        emit(a)
        assert writes == [(2, a)]
        emit(a)
        return (("keep", 2),)

    assert solve((a, b), run, append) == ((("keep", 2),), 4)
    assert writes == [(2, a), (3, a)]
    writes.clear()
    assert solve((), lambda emit: emit(b), append) == (None, 1)
    assert writes == [(0, b)]
    writes.clear()
    def exact(emit):
        emit(a)
        return ()

    assert solve((a,), exact, append) == ((), 1)

    def mismatch(records):
        def play(emit):
            for record in records:
                emit(record)
        try:
            solve((a, b), play, append)
        except HistoryConflict:
            assert not writes
        else:
            raise AssertionError("旧记录被改写或遗漏")

    mismatch((a,))
    mismatch((a, (x, y, None)))
    mismatch((a, (y, x, (2, 1))))
    error = OSError("中断")

    def stop(*args):
        raise error

    def interrupted(emit):
        emit(a)
        stop()

    attempts = []

    def reject(index, record):
        attempts.append((index, record))
        stop()

    for history, sink in (((a, b), append), ((), reject)):
        try:
            solve(history, interrupted, sink)
        except OSError as exc:
            assert exc is error
        else:
            raise AssertionError("不能吞掉原异常")
    assert not writes and attempts == [(0, a)]
