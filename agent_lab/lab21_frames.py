"""LAB-21 · 从无边界的字节读取中恢复一行一帧的消息。

chunks 是只能遍历一次的 bytes 迭代器。以 LF 分帧，紧邻 LF 的一个 CR 也去掉。
其他空白原样保留，空行忽略，空块不表示 EOF。严格 UTF-8 解码，返回字符串元组。
每行 LF 前最多 cap 字节，计入可选的 CR。cap 是非负整数。超限须立刻抛 ValueError，
不得再读取下一块。非法 UTF-8 或流结束时仍有未终止字节也抛 ValueError。
提示　想想 Netty 的累积缓冲区。字节长度与 Python 字符串长度有什么区别？
复盘　限制单行大小后，为什么还需要限制一整个响应的大小？
"""

from collections.abc import Iterator

HOOK = "frames"


def solve(chunks: Iterator[bytes], cap: int) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-21")


def check():
    data = "查\r\n\n x \ny\n".encode()
    for cut in range(len(data) + 1):
        assert solve(iter((data[:cut], b"", data[cut:])), 4) == ("查", " x ", "y"), cut
    assert solve(iter(()), 0) == (), "无数据"
    assert solve(iter((b"\r\n\n",)), 1) == (), "忽略空行"
    assert solve(iter((b"a\nb\nc\n",)), 1) == ("a", "b", "c"), "逐行计数"

    def oversized():
        yield b"12"
        yield b"34"
        raise AssertionError("超限之后不应继续读取")

    for chunks in (oversized(), iter((b"x\ny",)), iter((b"\xff\n",)),
                   iter(("查\r\n".encode(),)), iter((b"1234\n",))):
        try:
            solve(chunks, 3)
        except ValueError:
            continue
        raise AssertionError("非法流不能返回部分结果")
