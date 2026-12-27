"""LAB-179 哪些采样可能是最新一条？

输入来自同一主机和指标，各来源唯一、时钟相互独立。每个闭区间内任意整数时刻均可行。
若存在一种时间选择使某条读数不早于其他所有读数，它就是候选。并列也保留。
对每个候选，把区间收紧到它作为最新读数时可达到的最早和最晚时刻。
按 source 字典序返回新元组。空输入返回 ()。所有窗口有效，输入顺序无意义。

提示：试着让某个候选尽早成为最新，其他采集器分别能把时间推到多早？
复盘：类比 Java 消息消费者，最后入队的事件为何可能已经过时？
"""

from .freshness import Observation

HOOK = "latest_samples"


def solve(rows: tuple[Observation, ...]) -> tuple[Observation, ...]:
    raise NotImplementedError("TODO LAB-179")


def check():
    a = Observation("a", "100%", 1, 4)
    b = Observation("b", "40%", 4, 7)
    c = Observation("c", "40%", 5, 6)
    wide = Observation("d", "80%", -100, 10**12)
    assert solve(()) == ()
    assert solve((a,)) == (a,)
    assert solve((b, a)) == (Observation("a", "100%", 4, 4), b)
    expected = (Observation("b", "40%", 5, 7), c, Observation("d", "80%", 5, 10**12))
    assert solve((a, wide, c, b)) == expected
    assert solve((b, c, wide, a)) == expected
