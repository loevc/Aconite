"""LAB-453 生成器返回了文本，能证明它读完全部证据吗？

stream 是 LAB-452 借出的二进制流，已定位到开头。每行都是 audit_line
生成的合法 UTF-8 JSON，内容为 [版本, 状态文本]。generate 接收版本上界
high 和一个只能向前读取的迭代器，每次取出一个 (版本, 状态文本) 元组。
它只在调用期间同步取行，不关闭迭代器，可能提前返回，也可能抛出异常。

调用 generate 一次。按需逐行解码，调用前不读，每取一项只读一行。
正常返回后检查交给它的同一个迭代器，最多再取一项。若还有记录，
抛出 IncompleteAudit，不能交付部分文本，也不要继续排空流。没有剩余时
返回原文本。即使生成器没有主动探测结尾，读完最后一行也算完整。
空流允许零次取行。异常原样传播，生成失败后不得再读。不得关闭、回绕
或整体读取借来的流。额外空间只需容纳单行。

提示　类比 Go 逐条消费结果集。想想 next(iterator, sentinel) 的用途。
复盘　生成器可以读完所有行却只写第一条结论。如何验证报告真正覆盖了
每条需要披露的异常，而不仅是把输入读完？
"""

from collections.abc import Callable, Iterator
from io import BytesIO
from typing import BinaryIO

from .context_checkpoint import IncompleteAudit, audit_line

HOOK = "require_audit_consumption"
Generate = Callable[[int, Iterator[tuple[int, str]]], str]


def solve(high: int, stream: BinaryIO, generate: Generate) -> str:
    raise NotImplementedError("TODO LAB-453")


def check():
    rows = ((2, "待确认"), (5, "两行\n文本"), (9, "legacy"))
    lines = tuple(map(audit_line, rows))
    data = b"".join(lines)
    for count in range(4):
        calls = []
        with BytesIO(data) as stream:
            def take(high, source):
                calls.append(high)
                assert stream.tell() == 0 and iter(source) is source
                for index in range(count):
                    assert next(source) == rows[index]
                    assert stream.tell() == sum(map(len, lines[:index + 1]))
                return "报告"

            try:
                text = solve(11, stream, take)
            except IncompleteAudit:
                assert count < 3
                assert stream.tell() == sum(map(len, lines[:count + 1]))
            else:
                assert count == 3 and text == "报告"
            assert calls == [11] and not stream.closed
    with BytesIO() as stream:
        assert solve(0, stream, lambda high, source: "空") == "空"
    with BytesIO(data) as stream:
        assert solve(11, stream, lambda high, source: str(tuple(source))) == str(rows)
    error = RuntimeError("生成失败")

    def fail(high, source):
        assert next(source) == rows[0]
        raise error

    with BytesIO(data) as stream:
        try:
            solve(11, stream, fail)
        except RuntimeError as caught:
            assert caught is error and stream.tell() == len(lines[0])
        else:
            raise AssertionError("生成失败时应原样抛出")
