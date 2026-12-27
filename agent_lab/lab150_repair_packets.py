"""LAB-150 · 在补包预算内恢复一条调用的缺失数据。

spans 是 LAB-149 给出的已排序、不相交的缺包区间，左闭右开。budget
是最多可补回的不同数据包数。先检查全部缺口，预算不够直接返回 None，
不读取档案。否则按顺序对每个区间调用一次 fetch(key, start, end)。
允许乱序及完全相同的副本。逐区间验证调用 ID、data 类型和序号范围。
缺包、越界、冲突或混入其他调用均立即返回 None，不继续读取后续区间。
全部成功后按序号升序返回去重的 Packet 元组。没有缺口返回空元组。
提示　类比 Go 从消息档案恢复偏移量。先核算区间长度，不要展开巨大区间。
复盘　若档案只恢复了一部分，为什么不能立即把半段日志交给模型？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .multiplex import Packet

HOOK = "repair_packets"
Packets = tuple[Packet, ...]


def solve(key: str, spans: tuple[tuple[int, int], ...], budget: int,
          fetch: Callable[[str, int, int], Packets]) -> Packets | None:
    raise NotImplementedError("TODO LAB-150")


def check():
    spans = ((1, 3), (5, 6))
    a, b, c = (Packet("x", i, "data", str(i)) for i in (1, 2, 5))
    fetch = Mock(side_effect=[(b, a, b), (c,)])
    assert solve("x", (), 0, fetch) == ()
    assert solve("x", spans, 2, fetch) is None
    assert solve("x", ((0, 100_000),), 1, fetch) is None
    fetch.assert_not_called()
    assert solve("x", spans, 3, fetch) == (a, b, c)
    assert fetch.call_args_list == [call("x", 1, 3), call("x", 5, 6)]
    for bad in ((), (a, a), (a, b, c), (a, Packet("y", 2, "data", "2")),
                (a, Packet("x", 2, "done")), (a, b, Packet("x", 1, "data", "changed"))):
        source = Mock(return_value=bad)
        assert solve("x", spans, 4, source) is None
        source.assert_called_once_with("x", 1, 3)
    assert solve("x", spans, 3, Mock(side_effect=[(a, b), ()])) is None
