"""LAB-563 截取压缩日志的后半段，怎样让它脱离旧日志独立回放？

start 是非负起始位置。rows 是从 start 起连续的单次输入流，每行
为 (原绝对位置, 载荷)。原日志已校验，每种查询首次出现时写完整
记录 (复查集合, 保留集合, 冲突链或 None)，以后都直接引用首次
出现的绝对位置。输入可能只剩引用。单练无需完成 LAB-562。

返回惰性迭代器，输出从 0 连续编号的 (新位置, 载荷)。保留原顺序
与条数，每种查询在片段中首次出现时必须输出完整记录，后续直接
引用片段中首次出现的新位置。不要把旧前缀额外插入输出。

仅当首次遇到指向 start 之前的引用时调用 fetch(原绝对位置) 取回
对应完整记录，每个旧位置最多一次。不得扫描旧前缀、预读下一项
或修改原日志。输入与回查异常原样传播，不得跳过缺失记录。额外
空间 O(片段内不同查询数)。

提示　类比 Go 服务迁移数据时维护旧主键到新主键的映射。复盘
为什么旧位置数值恰好等于某个新位置时，仍不能直接沿用原引用？
"""

from collections.abc import Callable, Iterable, Iterator

HOOK = "relocate_peak_trials"
Record = tuple[frozenset[int], frozenset[int], tuple[int, ...] | None]
Row = tuple[int, Record | int]


def solve(start: int, rows: Iterable[Row], fetch: Callable[[int], Record]) -> Iterator[Row]:
    raise NotImplementedError("TODO LAB-563")


def check():
    empty = frozenset()
    a = (empty, frozenset({1}), None)
    b = (empty, frozenset({1, 5}), (1, 5))
    c = (frozenset({2}), empty, None)
    events = []

    def fetch(index):
        events.append(("fetch", index))
        return {0: a, 1: b}[index]

    def source():
        for i, payload in enumerate((1, c, 0, 1, 4, 0), 3):
            events.append(("read", i))
            yield i, payload

    assert list(solve(8, iter(()), fetch)) == []
    output = solve(3, source(), fetch)
    assert not events
    for i, payload in enumerate((b, c, a, 0, 1, 2)):
        row = next(output)
        assert row == (i, payload) and type(row[1]) is type(payload)
        expected = [("read", i + 3)]
        if i in (0, 2):
            expected.append(("fetch", 1 if i == 0 else 0))
        assert events == expected
        events.clear()
    assert list(output) == []
    assert list(solve(0, enumerate((a, 0)), fetch)) == [(0, a), (1, 0)]
    assert not events
    start = 10**12
    assert list(solve(start, enumerate((0, 0), start), fetch)) == [(0, a), (1, 0)]
    assert events == [("fetch", 0)]

    error = OSError("旧日志不可读")

    def fail(index):
        assert index == 0
        raise error

    def broken():
        yield 3, c
        raise error

    for rows in (broken(), iter(((3, c), (4, 0), (5, 3)))):
        output = solve(3, rows, fail)
        assert next(output) == (0, c)
        try:
            next(output)
        except OSError as exc:
            assert exc is error
        else:
            raise AssertionError("不能跳过缺失记录")
