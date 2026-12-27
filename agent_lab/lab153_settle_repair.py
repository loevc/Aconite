"""LAB-153 · 补包请求发出后，原始数据才到达。

wanted 是一次已发出的补包请求中互不重复的非负序号。arrivals 和 archive
分别为等待期间收到的原始数据和档案响应。两个来源都可能乱序、重复或缺失。
只接受指定 key、序号在 wanted 内的 data 包。同序号内容必须完全相同，
包括同一来源内部的副本。违规抛 ValueError，不能靠覆盖顺序消除冲突。

返回 Settlement。billed 按档案实际返回的不同序号计费，即使原包也到了。
redundant 统计两边都返回的不同序号数。missing 为两边都没返回的序号，
按升序排列。若仍有缺口，merged 必须为空元组，否则返回按序号升序排列的
全部去重数据包。这里仅结算本次请求，不要求包含整条工具流。
提示　类比 Java 的批量读回执，将档案计费和业务交付分别核算。
复盘　同一个包在请求发出前到达和发出后到达，对费用有什么不同？
"""

from .multiplex import Packet, Settlement

HOOK = "settle_repair"
Packets = tuple[Packet, ...]


def solve(key: str, wanted: tuple[int, ...], arrivals: Packets, archive: Packets) -> Settlement:
    raise NotImplementedError("TODO LAB-153")


def check():
    a, b, c = (Packet("x", i, "data", str(i)) for i in (1, 4, 7))
    assert solve("x", (), (), ()) == Settlement(0, 0, (), ())
    assert solve("x", (7, 1, 4), (b, a, b), (c, b, c)) == Settlement(2, 1, (), (a, b, c))
    assert solve("x", (4, 1), (b, a), ()) == Settlement(0, 0, (), (a, b))
    assert solve("x", (7, 1, 4), (b,), (b, b)) == Settlement(1, 1, (1, 7), ())
    other = Packet("x", 1, "data", "changed")
    for late, fetched in (((a,), (other,)), ((a, other), ()), ((), (a, other)),
                          ((c,), ()), ((), (Packet("y", 1, "data", "1"),)),
                          ((Packet("x", 1, "done"),), ())):
        try:
            solve("x", (1, 4), late, fetched)
        except ValueError:
            continue
        raise AssertionError("缺包时也要检查来源、范围及副本冲突")
