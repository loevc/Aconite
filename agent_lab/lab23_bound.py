"""LAB-23 · 在分帧前限制一个模型回合的传输成本。

返回一个惰性迭代器，按原样逐块交付 bytes，不合并、不丢弃空块。
整个输入最多 byte_cap 字节和 read_cap 块，两者均为非负整数。空块也占一次读取。
碰到首个会越界的块，抛 ValueError，不交付该块或其前缀，不预读下一块。
恰好耗尽配额仍需区分输入自然结束和出现多余块。
提示　想象 Go 中给 Reader 包一层计数器。区分调用 solve 和拉取下一项的时机。
复盘　为什么单行长度和拼接文本长度都很小，仍有可能消耗大量读取？
"""

from collections.abc import Iterator

HOOK = "bound"


def solve(chunks: Iterator[bytes], byte_cap: int, read_cap: int) -> Iterator[bytes]:
    raise NotImplementedError("TODO LAB-23")


def check():
    assert tuple(solve(iter(()), 0, 0)) == (), "空流"
    assert tuple(solve(iter((b"", b"ab", b"c")), 3, 3)) == (b"", b"ab", b"c"), "恰好用完"
    assert tuple(solve(iter((b"",)), 0, 1)) == (b"",), "空块也要保留"
    for extra, size, count in [(b"bc", 2, 8), (b"", 8, 1), (b"b", 8, 1)]:
        reads = []

        def source():
            reads.append(1)
            yield b"a"
            reads.append(2)
            yield extra
            raise AssertionError("越界后仍在读取")

        limited = solve(source(), size, count)
        assert not reads, "调用时不能读取"
        assert next(limited) == b"a" and reads == [1], "拉取一块不能预读下一块"
        try:
            next(limited)
        except ValueError:
            continue
        raise AssertionError("越界块不得交付")
