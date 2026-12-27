"""LAB-147 · 折叠乱序、重投和失败的工具回包。

calls 的 key 唯一。按 key 分组，每组按 seq 从 0 连续递增，允许任意到达
顺序。同一 key 和 seq 允许完全相同的副本，内容冲突则抛 ValueError。
每组由零或多个 data 和唯一末包组成。done 文本必须为空，成功值为按序
拼接的 data 文本（允许空串），error 字段为 None。error 末包携带非空白
错误码，原样保留，丢弃全部 data，value 为 None。按调用顺序返回 Answer。
未知调用、缺组、缺包、非法包形或终态不唯一均抛 ValueError。seq 已是整数。
提示　类比消息队列的分区偏移量，收到末包时前面的包可能还在路上。
复盘　为什么缺包不能直接当作工具超时？
"""

from .dialogue import Call
from .multiplex import Answer, Packet

HOOK = "fold_packets"


def solve(calls: tuple[Call, ...], stream: tuple[Packet, ...]) -> tuple[Answer, ...]:
    raise NotImplementedError("TODO LAB-147")


def check():
    a, b = Call("z", "logs"), Call("a", "logs")
    first, second = Packet("z", 0, "data", "a "), Packet("z", 1, "data", "b")
    end = Packet("z", 2, "done")
    failed = Packet("a", 1, "error", "timeout")
    stream = (failed, end, second, first, Packet("a", 0, "data", "partial"), end, second)
    assert solve((a, b), stream) == (Answer(a, "a b", None), Answer(b, None, "timeout"))
    assert solve((), ()) == ()
    assert solve((a,), (Packet("z", 0, "done"),)) == (Answer(a, "", None),)
    for bad in ((), (first,), (first, end), (first, second, end, failed),
                (first, second, end, Packet("z", 1, "data", "c")),
                (Packet("z", 0, "done"), second, end), (Packet("z", -1, "done"),),
                (Packet("z", 0, "error", " "),), (Packet("z", 0, "done", "!"),),
                (Packet("z", 0, "other"),)):
        try:
            solve((a,), bad)
        except ValueError:
            continue
        raise AssertionError(f"应拒绝 {bad}")
