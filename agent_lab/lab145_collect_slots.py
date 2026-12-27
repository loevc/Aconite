"""LAB-145 · 从交错片段中收齐模型提出的多条调用。

流至少包含一个槽，slot 是非负整数，最终编号从 0 连续，开启顺序任意。
每槽严格经历一次 open、零或多次 data、一次 close。open 的 text 是全局
唯一且非空白的调用 ID，原样比较。data 原样拼接，每槽独立限制 cap 个
UTF-8 字节，cap 非负。close 文本必须为空，关闭时已拼接内容不能全为空白。
流结束才按槽号升序返回 Proposal 元组。任何违规抛 ValueError，能立即
判定的错误不要继续读流。此层不解析 JSON，合法文本也不能提前提交。
提示　类比 Go 多路复用协议，每条流有独立状态。一个槽关闭后仍可能有尾帧。
复盘　只限制每槽大小，能否限制整个回合的内存？
"""

from collections.abc import Iterator

from .multiplex import Part, Proposal

HOOK = "collect_slots"


def solve(parts: Iterator[Part], cap: int) -> tuple[Proposal, ...]:
    raise NotImplementedError("TODO LAB-145")


def check():
    a, b = Part(0, "open", "a"), Part(1, "open", "b")
    x, y = Part(0, "data", "中"), Part(1, "data", " ab")
    end, done = Part(0, "close"), Part(1, "close")
    assert solve(iter((b, a, y, x, done, end)), 3) == (Proposal("a", "中"), Proposal("b", " ab"))
    assert solve(iter((a, x, x, end)), 6) == (Proposal("a", "中中"),)
    for seq in ((), (a, x), (b, y, done), (x,), (a, end), (a, a, x, end),
                (a, x, end, end), (a, x, end, x), (a, x, Part(0, "close", "!")),
                (a, Part(0, "data", " "), end), (Part(0, "open", " "), x, end),
                (a, x, end, Part(1, "open", "a"), y, done), (a, Part(0, "other"), x, end)):
        try:
            solve(iter(seq), 6)
        except ValueError:
            continue
        raise AssertionError(f"应拒绝 {seq}")

    def oversized():
        yield a
        yield x
        yield x
        raise AssertionError("已超出累计字节上限，不应继续读取")

    try:
        solve(oversized(), 5)
    except ValueError:
        return
    raise AssertionError("应拒绝超限片段")
