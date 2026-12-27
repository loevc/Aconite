"""LAB-93 · 监控面板和告警机器人可能转发同一次测量。

signals 属于同一个故障。origin 是原始采样 ID，channel 是转发渠道。
选择每个 origin 第一次出现的原始下标，按首次出现顺序返回元组。
相同 origin 的 sensor（含名称和两项概率）及 positive 必须一致，否则抛
ValueError 拒绝整批。不同 origin 即使来自同一渠道且值相同，也应各保留一次。
本题假设不同 origin 在给定原因后独立；真实系统中不同 ID 也可能共享误差。
提示　类比 Go 事件消费，区分原始事件标识与消息的传输路径。
复盘　如果两支探针都受同一物理传感器偏差影响，单靠 ID 去重还会遗漏什么？
"""

from fractions import Fraction

from .uncertainty import Sensor, Signal

HOOK = "origins"


def solve(signals: tuple[Signal, ...]) -> tuple[int, ...]:
    raise NotImplementedError("TODO LAB-93")


def check():
    f = Fraction
    sensor = Sensor("s", f(3, 4), f(1, 4))
    a = Signal("x", "z", sensor, True)
    b = Signal("x", "a", sensor, True)
    copy = Signal("y", "z", Sensor("s", f(3, 4), f(1, 4)), True)
    assert solve(()) == ()
    assert solve((a, copy, b, a, b)) == (0, 2), "保留不同采样，忽略转发"
    assert solve((b, a, copy)) == (0, 1)
    for changed in (Signal("y", "z", sensor, False),
                    Signal("x", "z", Sensor("s", f(1), f(1, 4)), True),
                    Signal("x", "z", Sensor("t", f(3, 4), f(1, 4)), True)):
        try:
            solve((a, b, copy, changed))
        except ValueError:
            continue
        raise AssertionError("同一采样的矛盾信息不能进入概率更新")
