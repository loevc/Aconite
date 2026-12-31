"""LAB-564 两段独立压缩的试算日志有重叠，如何验证并接续右段？

left 是从全局位置 0 开始的压缩载荷元组。right 是从全局位置 start
开始的单次载荷流，0 <= start <= len(left)，可能完全包含在左段内。
两段各自在本地从 0 编号，已单独校验。每个查询首次出现写完整记录
(复查集合, 保留集合, 冲突链或 None)，后续写首次出现的本地位置。
同一版本中，前两个字段唯一决定结果。单练无需完成前题。

返回惰性迭代器，只产出右段超过左段末尾的 (全局位置, 载荷)。
重叠区须逐条比较展开后的完整记录。新增部分引用合并后首次出现的
全局位置，包括左段中只在重叠区之前出现过的查询。全新查询首次
写完整记录，后续直接引用。两段中相同的整数未必指向同一条记录。

重叠内容不符或同一查询结果变化时抛出 SpliceConflict(全局位置)。
不得预读下一条或跳过重叠校验，即使没有新行也要在迭代时核对。
输入异常原样传播，不修改左段。平均线性时间，额外空间与不同查询
数成正比。提示　类比 Java 中分片合并，分别维护本地编号与全局
首次位置。复盘　为什么不能统一给右段引用加上 start？
"""

from collections.abc import Iterable, Iterator

HOOK = "splice_peak_trials"
Record = tuple[frozenset[int], frozenset[int], tuple[int, ...] | None]
Payload = Record | int


class SpliceConflict(ValueError):
    """两段日志首次不一致的全局位置。"""


def solve(
    left: tuple[Payload, ...], start: int, right: Iterable[Payload],
) -> Iterator[tuple[int, Payload]]:
    raise NotImplementedError("TODO LAB-564")


def check():
    x, y = frozenset({1}), frozenset({2})
    a, b, c = (x, y, None), (y, x, (2, 1)), (x, x, (1,))
    assert list(solve((), 0, iter((a, 0)))) == [(0, a), (1, 0)]
    assert list(solve((a, b), 2, iter(()))) == []
    assert list(solve((a, b, 0, 1), 2, iter((a,)))) == []
    assert list(solve((a, b), 2, iter((b, 0, a, 2)))) == [(2, 1), (3, 1), (4, 0), (5, 0)]
    reads = []

    def stream():
        for i, payload in enumerate((b, 0, a, 0, c, 4, 2)):
            reads.append(i)
            yield payload

    output = solve((a, b, 1), 1, stream())
    assert not reads
    for i, payload in enumerate((0, 1, c, 5, 0), 3):
        row = next(output)
        assert row == (i, payload) and type(row[1]) is type(payload)
        assert reads == list(range(i))
    assert list(output) == []

    def reject(left, start, values, index):
        def rows():
            yield from values
            raise AssertionError("冲突后不得继续读取")

        output = solve(left, start, rows())
        try:
            next(output)
        except SpliceConflict as exc:
            assert exc.args == (index,)
        else:
            raise AssertionError("未拒绝冲突")

    reject((a, b, 0), 1, (b, 0), 2)
    reject((a, b), 0, (b,), 0)
    reject((a, b), 2, ((x, y, (1,)),), 2)
    error = OSError("分片读取中断")

    def broken():
        yield b
        raise error

    output = solve((a,), 1, broken())
    assert next(output) == (1, b)
    try:
        next(output)
    except OSError as exc:
        assert exc is error
    else:
        raise AssertionError("读取异常必须传播")
