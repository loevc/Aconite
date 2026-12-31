"""LAB-559 额度耗尽时，怎样留下可按顺序回放的完整查询记录？

search 是同步只读搜索器，调用 search(trial) 会返回建议元组或
表示无解的 None，并原样传播 trial 的异常。trial 接收复查和保留
编号的两个 frozenset，返回冲突链元组或表示可行的 None。它可能
在内部读取缓存，也可能因额度耗尽抛出异常。单练无需完成前题。

返回一个包装后的搜索器，构造时不做查询或写入。每次执行时调用
原搜索器一次，透传最终返回值。每次逻辑查询都要调用传入的 trial，
成功后同步调用 append((复查集合, 保留集合, 结果))，写入成功后
才能把结果交给搜索器。重复查询、缓存命中与 None 结果都必须记录。

append 由调用方提供，负责原子追加到本轮日志。查询失败不追加，
追加失败不交付结果。任何异常均原样传播，不重试，不回滚先前记录。
不得等搜索结束再批量写入。除调用方日志外只用常数额外空间。

提示　类比 Java 拦截器，区分底层调用完成与上层收到响应两个时刻。
复盘　如果只在缓存未命中时写日志，下次按顺序回放会在哪里偏离？
"""

from collections.abc import Callable

HOOK = "record_peak_trials"
Ids = frozenset[int]
Chain = tuple[int, ...] | None
Trial = Callable[[Ids, Ids], Chain]
Search = Callable[[Trial], tuple[tuple[str, int], ...] | None]
Record = tuple[Ids, Ids, Chain]


def solve(search: Search, append: Callable[[Record], None]) -> Search:
    raise NotImplementedError("TODO LAB-559")


def check():
    a, b = frozenset({1}), frozenset({2})
    first, second = (a, b, (1, 2)), (b, a, None)
    events = []

    def trial(r, k):
        events.append(("trial", r, k))
        return (1, 2) if r == a else None

    def search(query):
        events.append("start")
        for r, k, answer in (first, first, second):
            assert query(r, k) == answer
            events.append("received")
        return ()

    wrapped = solve(search, events.append)
    assert not events
    for _ in range(2):
        assert wrapped(trial) == ()
        assert events == ["start", ("trial", a, b), first, "received",
                          ("trial", a, b), first, "received",
                          ("trial", b, a), second, "received"]
        events.clear()
    assert solve(lambda query: None, events.append)(trial) is None
    assert not events

    error = RuntimeError("中断")

    def fail(*args):
        events.append("failed")
        raise error

    def partial(query):
        query(a, b)
        query(b, a)
        raise AssertionError("失败后不得继续")

    for planner, sink, live, expected in (
        (partial, events.append, lambda r, k: (1, 2) if r == a else fail(), [first, "failed"]),
        (search, fail, trial, ["start", ("trial", a, b), "failed"]),
        (fail, events.append, trial, ["failed"]),
    ):
        events.clear()
        try:
            solve(planner, sink)(live)
        except RuntimeError as exc:
            assert exc is error and events == expected
        else:
            raise AssertionError("异常必须原样传播")
