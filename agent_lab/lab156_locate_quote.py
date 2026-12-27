"""LAB-156 · 找出模型引用覆盖的工具数据包。

packets 是同一调用已经完整恢复的 data 包，按连续序号排列，文本可为空。
quote 使用拼接后原始 UTF-8 字节的左闭右开区间。起止必须为严格整数，
区间非空且不越界，两端均在字符边界上，区间内容与 text 逐字相同。
不满足任意条件返回 None。通过时按顺序返回实际贡献字节的包序号元组。
跳过空包。不能改写空白或自动搜索其他位置来修复错位的引用。
提示　对比 Go 的字符串字节下标与 Python 的字符串字符下标。
复盘　如果两段日志的文字相同，为什么仍要保留原始字节位置？
"""

from .excerpts import Quote
from .multiplex import Packet

HOOK = "locate_quote"


def solve(packets: tuple[Packet, ...], quote: Quote) -> tuple[int, ...] | None:
    raise NotImplementedError("TODO LAB-156")


def check():
    rows = tuple(Packet("x", i, "data", s) for i, s in enumerate(("中a", "", "🧭", " a")))
    assert solve(rows, Quote(3, 8, "a🧭")) == (0, 2)
    assert solve(rows, Quote(4, 8, "🧭")) == (2,)
    assert solve(rows, Quote(9, 10, "a")) == (3,)
    assert solve(rows, Quote(0, 10, "中a🧭 a")) == (0, 2, 3)
    for q in (Quote(1, 4, "a"), Quote(4, 7, "🧭"), Quote(8, 9, "a"), Quote(8, 10, "a"),
              Quote(-1, 10, "a"), Quote(9, 11, "a"), Quote(3, 3, ""), Quote(False, 3, "中")):
        assert solve(rows, q) is None, f"应拒绝 {q}"
    assert solve((), Quote(0, 1, "a")) is None
