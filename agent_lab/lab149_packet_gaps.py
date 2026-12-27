"""LAB-149 · 只请求丢失的工具回包。

输入属于一次调用，已检查包形、非负序号和重复一致性。可能乱序或有
完全相同的重投。若未收到 done 或 error 末包，返回 None，表示继续等。
否则末包序号 n 是数据包数量，所有 data 序号都小于 n。返回 [0,n) 内
缺失序号的极大连续区间，按起点升序排列为二元组的元组。区间左闭右开，
没有缺包返回 ()。序号可能很大，时间和空间不能与 n 成正比。
提示　类比 Go 消息消费者处理稀疏偏移量，思考相邻两个已知位置之间有什么。
复盘　为什么收到末包后才能确认最后一个缺失区间的边界？
"""

from .multiplex import Packet

HOOK = "packet_gaps"


def solve(stream: tuple[Packet, ...]) -> tuple[tuple[int, int], ...] | None:
    raise NotImplementedError("TODO LAB-149")


def check():
    def data(i):
        return Packet("c", i, "data", "x")

    end = Packet("c", 8, "done")
    assert solve(()) is None
    assert solve((data(3), data(0))) is None
    assert solve((Packet("c", 0, "done"),)) == ()
    assert solve((end, end)) == ((0, 8),)
    assert solve((data(5), end, data(2), data(5), data(3))) == ((0, 2), (4, 5), (6, 8))
    assert solve((data(1), Packet("c", 2, "error", "timeout"), data(0))) == ()
    assert solve((Packet("c", 4, "error", "timeout"), data(0))) == ((1, 4),)
    assert solve((data(0), Packet("c", 100_000, "done"))) == ((1, 100_000),)
