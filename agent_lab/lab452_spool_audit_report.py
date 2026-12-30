"""LAB-452 证据放不进内存，如何在释放快照后完整交给报告生成器？

source 沿用 LAB-451，进入一次得到 (版本上界, 证据迭代器)。每行是
(版本, 状态文本)。用 audit_line 将每行编码成带换行的 UTF-8 JSON。
open_spool(memory) 创建一个空的二进制临时流，超过 memory 字节时自动
转存磁盘。memory 为正，limit 是独立的非负总字节上限，可能小于 memory。

只创建一次流，按顺序逐行写入。每次读取下一行前须写完当前行，不能
缓存全集。若下一行会使累计字节数超过 limit，不能写入该行，立即停读，
关闭资源并返回 ("overflow", None)。空集与恰好满额均可生成。
完整写入后退出快照，将流定位到开头，再调用一次 render(上界, 流)，
返回 ("ready", 文本)。render 只借用流，返回或抛错后都由你关闭流。
读取、写入、退出或生成失败时清理资源，原样传播异常，不能交付半份报告。

提示　类比 Java 的 try-with-resources。思考哪个资源需要活得更久，
以及中文字符数和编码字节数是否一致。只使用提供的临时流，不另建文件。
复盘　如果生成器只读了部分记录就返回，怎样发现报告漏掉了证据？
"""

from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager
from tempfile import SpooledTemporaryFile
from typing import BinaryIO

from .context_checkpoint import audit_line

HOOK = "spool_audit_report"
Source = AbstractContextManager[tuple[int, Iterator[tuple[int, str]]]]


def solve(source: Source, memory: int, limit: int, open_spool: Callable[[int], BinaryIO],
          render: Callable[[int, BinaryIO], str]) -> tuple[str, str | None]:
    raise NotImplementedError("TODO LAB-452")


def check():
    rows = ((2, "待确认"), (5, "换行\n记录"))
    first, last = map(audit_line, rows)
    total = len(first) + len(last)
    streams = []
    events = []
    failure = RuntimeError("模拟异常")

    class Tracked(SpooledTemporaryFile):
        def write(self, data):
            events.append(bytes(data))
            return super().write(data)

    def factory(size):
        assert size == len(first)
        streams.append(Tracked(max_size=size, mode="w+b"))
        return streams[-1]

    @contextmanager
    def source(data, crash=False):
        def read():
            for row in data:
                events.append(row)
                yield row
            if crash:
                raise failure

        try:
            yield 9, read()
        finally:
            events.append("exit")

    def render(high, stream):
        assert high == 9 and stream is streams[-1] and stream.tell() == 0
        assert events[-1] == "exit"
        events.append(stream.read())
        return "完成"

    for data, limit, expected, trace in (
        ((), 0, ("ready", "完成"), ["exit", b""]),
        (rows, total, ("ready", "完成"), [rows[0], first, rows[1], last, "exit", first + last]),
        (rows, total - 1, ("overflow", None), [rows[0], first, rows[1], "exit"]),
        (rows, len(first) - 1, ("overflow", None), [rows[0], "exit"]),
    ):
        events.clear()
        count = len(streams)
        assert solve(source(data), len(first), limit, factory, render) == expected
        assert events == trace and len(streams) == count + 1 and streams[-1].closed

    def fail_render(high, stream):
        assert events[-1] == "exit" and not stream.closed
        raise failure

    for crash in (True, False):
        events.clear()
        count = len(streams)
        try:
            solve(source(rows, crash), len(first), total, factory, render if crash else fail_render)
        except RuntimeError as caught:
            assert caught is failure and events[-1] == "exit"
            assert len(streams) == count + 1 and streams[-1].closed
        else:
            raise AssertionError("不能吞掉读取或生成异常")
