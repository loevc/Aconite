"""LAB-567 每个分片都建议重试，怎样避免整批请求被放大？

events 是多个分片共享的一次性事件流，每项为 (毫秒时间戳, 动作)。
时间为非负整数，非递减，同毫秒按输入顺序。original 表示一次
初始请求已发出，其余是失败分类建议 retry、reject 或 inspect。
上游保证初始请求不重复上报，每个建议只送达一次。无需完成前题。

返回惰性迭代器，每个事件产出 (决定, 窗口内初始请求数, 窗口内
获准重试数)，计数均为处理后值。窗口为 (当前时刻 - window, 当前
时刻]。original、reject、inspect 原样返回决定，只有 original
增加初始请求数。遇到 retry 时，若放行后获准重试数不超过初始请求
数乘以 numerator / denominator，决定为 retry，否则为 defer。
两个计数独立到期，推迟不排队、不计数。只作决定，不发送请求。

window、numerator、denominator 均为正整数，允许大整数。使用精确
比较。每次只读一个事件，输入异常原样传播。总时间 O(事件数)，
空间限于当前窗口的计数事件。提示　类比 Go 网关分别维护两个
按时间过期的队列。复盘　若把重试也算作初始请求，会怎样改变
下一轮可用的重试额度？
"""

from collections.abc import Iterable, Iterator

HOOK = "limit_peak_retries"


def solve(
    events: Iterable[tuple[int, str]], window: int, numerator: int, denominator: int,
) -> Iterator[tuple[str, int, int]]:
    raise NotImplementedError("TODO LAB-567")


def check():
    assert list(solve(iter(()), 1, 1, 1)) == []
    reads = []

    def stream():
        for i, event in enumerate((
            (0, "retry"), (0, "original"), (0, "retry"), (1, "original"),
            (2, "retry"), (2, "retry"), (10, "inspect"), (10, "original"),
            (10, "retry"), (11, "reject"), (12, "original"), (12, "retry"),
            (10**18, "retry"),
        )):
            reads.append(i)
            yield event

    output = solve(stream(), 10, 1, 2)
    assert not reads
    expected = (
        ("defer", 0, 0), ("original", 1, 0), ("defer", 1, 0), ("original", 2, 0),
        ("retry", 2, 1), ("defer", 2, 1), ("inspect", 1, 1), ("original", 2, 1),
        ("defer", 2, 1), ("reject", 1, 1), ("original", 2, 0), ("retry", 2, 1),
        ("defer", 0, 0),
    )
    for i, row in enumerate(expected):
        assert next(output) == row and len(reads) == i + 1
    assert list(output) == []
    n = 10**30
    pair = ((5, "original"), (5, "retry"))
    assert list(solve(pair, 1, n - 1, n))[-1] == ("defer", 1, 0)
    assert list(solve(pair + ((5, "retry"),), 1, 2, 1))[-1] == ("retry", 1, 2)
    error = OSError("事件流中断")

    def broken():
        yield 0, "original"
        raise error

    output = solve(broken(), 1, 1, 1)
    assert next(output) == ("original", 1, 0)
    try:
        next(output)
    except OSError as exc:
        assert exc is error
    else:
        raise AssertionError("不能吞掉事件流异常")
