"""LAB-562 如何逐条还原压缩日志，在第一处坏引用前停下？

rows 是同一版本从位置 0 开始的一次性输入流。每项是 (位置, 载荷)
二元组。位置必须连续。载荷只能是完整记录或指向更早完整记录的
绝对位置。位置与引用必须是内置 int，不能用 bool。完整记录为
(复查集合, 保留集合, 冲突链或 None)，元组内部字段已由上游校验。
单练无需完成 LAB-561。

同一对复查、保留集合只能出现一次完整记录，后续必须直接引用它。
即使结果相同也拒绝重复完整记录。禁止引用另一条引用。返回惰性
迭代器，逐条产出展开后的完整记录，保留重复项，不能预读下一行。
首个错误抛出 BadTrialRow(期望位置)，该行不得产出，后续不得读取。
输入流自身抛出的异常原样传播。

额外空间 O(不同查询数)，不能保存所有引用。提示　类比 Go 中流式
消费日志，区分逻辑位置和完整记录的序号。复盘　若误把引用位置
也放入完整记录索引，哪些异常数据会被当成正常历史？
"""

from collections.abc import Iterable, Iterator

HOOK = "expand_peak_trials"
Record = tuple[frozenset[int], frozenset[int], tuple[int, ...] | None]


class BadTrialRow(ValueError):
    """首个无法还原的逻辑位置。"""


def solve(rows: Iterable[tuple[int, object]]) -> Iterator[Record]:
    raise NotImplementedError("TODO LAB-562")


def check():
    x, y = frozenset({1}), frozenset({2})
    a, b = (x, y, None), (y, x, (2, 1))
    assert tuple(solve(iter(()))) == ()
    reads = []

    def stream():
        for i, payload in enumerate((a, 0, b, 2, 0)):
            reads.append(i)
            yield i, payload

    decoded = solve(stream())
    assert not reads
    for i, expected in enumerate((a, a, b, b, a)):
        assert next(decoded) == expected
        assert reads == list(range(i + 1))
    assert list(decoded) == []

    def reject(prefix, bad):
        def source():
            yield from enumerate(prefix)
            yield bad
            raise AssertionError("坏行之后不得继续读取")

        output = solve(source())
        for _ in prefix:
            next(output)
        try:
            next(output)
        except BadTrialRow as exc:
            assert exc.args == (len(prefix),)
        else:
            raise AssertionError("错误记录进入回放")

    reject((), (0, 0))
    reject((), (False, a))
    for bad in ((0, b), (2, b), (1, -1), (1, 2), (1, False), (1, 0.0),
                (1, None), (1, a), (1, (x, y, (1, 2)))):
        reject((a,), bad)
    reject((a, 0), (2, 1))
    error = OSError("读取失败")

    def broken():
        yield 0, a
        raise error

    records = solve(broken())
    assert next(records) == a
    try:
        next(records)
    except OSError as exc:
        assert exc is error
    else:
        raise AssertionError("读取失败不能视为正常结束")
