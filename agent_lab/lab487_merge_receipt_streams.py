"""LAB-487 三份迁移归档有重叠，怎样按版本交付并及时发现冲突？

sources 是一组无参工厂，按输入顺序调用，每个返回一个支持 close()
的迭代器。每路按版本严格递增，允许空流和跳号。条目为 (版本, 回执)，
回执为 (任务编号, 状态, 费用)。同一版本可能同时出现在多路。

返回可关闭的惰性生成器。首次读取时才打开各路，按版本升序产出
所有条目的并集。同版本内容完全一致只产出一次。如有分歧，在交付
该版本前抛出 ValueError，先前已交付版本仍有效。无需填补版本缺口。

每路最多缓存一个尚未交付的条目。当前版本交付后，等调用方再次
请求时才能向对应来源取下一条。正常耗尽、提前关闭、工厂或读取
异常时都要关闭全部已获得的流。close 不抛错，其他异常原样传播。
要求额外空间 O(k)，每条输入的处理成本 O(log(k+1))，k 是来源数。

提示　类比 Java 多路归并的优先队列。想想为什么每路只看首条就能
判定当前最小版本有无分歧。contextlib.ExitStack 可管理数量不定的
资源。无需完成 LAB-486。复盘　若单路也能重复同版本，何时才能交付？
"""

from collections.abc import Callable, Generator

HOOK = "merge_receipt_streams"
Entry = tuple[int, tuple[int, str, int]]
Stream = Generator[Entry, None, None]


def solve(sources: tuple[Callable[[], Stream], ...]) -> Stream:
    raise NotImplementedError("TODO LAB-487")


def check():
    a, b, c = ((v, (2, "running", v)) for v in (1, 3, 9))
    events = []

    def source(name, rows):
        def read():
            try:
                for row in rows:
                    events.append((name, row[0]))
                    yield row
            finally:
                events.append((name, "closed"))

        def open_stream():
            events.append((name, "open"))
            return read()
        return open_stream

    sources = (source("x", (a, c)), source("y", (b, c)), source("z", (a, b, c)))
    stream = solve(sources)
    assert not events
    assert next(stream) == a
    assert [n for n, v in events if v == "open"] == ["x", "y", "z"]
    assert sorted((n, v) for n, v in events if v != "open") == [("x", 1), ("y", 3), ("z", 1)]
    stream.close()
    assert sorted(n for n, v in events if v == "closed") == ["x", "y", "z"]
    assert tuple(solve((*sources, source("empty", ())))) == (a, b, c)
    assert tuple(solve(())) == ()
    events.clear()
    other = (3, (2, "done", 3))
    stream = solve((source("x", (a, b, c)), source("y", (other, c))))
    assert next(stream) == a
    try:
        next(stream)
    except ValueError:
        assert sorted(n for n, v in events if v == "closed") == ["x", "y"]
        assert not any(v == 9 for _, v in events)
    else:
        raise AssertionError("同版本回执冲突，不能交付")

    failure = OSError("读取中断")

    def broken():
        yield b
        raise failure

    events.clear()
    try:
        tuple(solve((source("x", (a, c)), broken)))
    except OSError as exc:
        assert exc is failure and ("x", "closed") in events
    else:
        raise AssertionError("读取异常应原样传播")

    held = (row for row in (a, b))

    def unavailable():
        raise failure

    try:
        next(solve((lambda: held, unavailable)))
    except OSError as exc:
        assert exc is failure and next(held, None) is None
    else:
        raise AssertionError("后续工厂失败时也要关闭先前取得的流")
