"""LAB-178 采集器究竟何时读到磁盘用量？

两端都用整数毫秒，远端时刻 = 本地时刻 + 未知固定偏移，可正可负。
每个 Ping 的远端打点发生在本地发出至收到之间，含端点。网络往返不要求对称。
stamp 是远端采样时刻，换算到本地后不得晚于 arrived。校时和采样相互独立，
允许缓存和负时刻。返回满足全部约束的最紧本地闭区间 (最早, 最晚)。
缺少校时、任一往返倒置、约束矛盾均返回 None。只用整数，不枚举毫秒。

提示：把每轮观测画到同一条偏移量数轴。偏移越大，本地采样时刻如何变化？
复盘：类比 Go 服务的 RPC 延迟，直接拿往返中点会额外引入什么假设？
"""

from dataclasses import replace

from .freshness import OLD, Ping, Sample

HOOK = "sample_window"


def solve(sample: Sample) -> tuple[int, int] | None:
    raise NotImplementedError("TODO LAB-178")


def check():
    assert solve(OLD) == (92, 96)
    assert solve(replace(OLD, arrived=92)) == (92, 92)
    assert solve(replace(OLD, arrived=91)) is None
    assert solve(replace(OLD, pings=())) is None
    assert solve(replace(OLD, pings=(Ping(5, 10, 4),))) is None
    assert solve(replace(OLD, pings=(Ping(1, 2, 1), Ping(2, 4, 2)))) is None
    assert solve(Sample("a", "", 3, 20, (Ping(10, 5, 12),))) == (8, 10)
    assert solve(Sample("b", "", 2**60, 1, (Ping(0, 2**60 + 1, 0),))) == (-1, -1)
