"""LAB-90 · 不完美的磁盘探针响了，磁盘已满的概率是多少？

只有 storage 和 quota 两种互斥且穷尽的原因。prior 为 storage 的先验概率。
sensor.hit 是发生 storage 时探针报阳性的概率，false_alarm 是发生 quota
时报阳性的概率。positive 为此次观测，False 表示阴性。输入均为有效概率。
返回给定本次观测后 storage 的条件概率，使用 Fraction 精确计算。
若这次观测在当前先验下总概率为零，抛 ValueError，不能凭空恢复到均匀先验。
提示　像 Go 表驱动测试那样画一个两行两列的联合概率表。只看实际发生的那一列。
复盘　两个机房的探针性能相同，为什么收到告警后对磁盘故障的判断仍可能不同？
"""

from fractions import Fraction

from .uncertainty import Sensor

HOOK = "posterior"


def solve(prior: Fraction, sensor: Sensor, positive: bool) -> Fraction:
    raise NotImplementedError("TODO LAB-90")


def check():
    f = Fraction
    sensor = Sensor("x", f(3, 4), f(1, 4))
    result = solve(f(1, 4), sensor, True)
    assert isinstance(result, Fraction) and result == f(1, 2), "后验不等于命中率"
    assert solve(f(1, 4), sensor, False) == f(1, 10), "阴性也能提供信息"
    assert solve(f(2, 7), Sensor("y", f(1, 3), f(1, 3)), True) == f(2, 7)
    assert solve(f(0), sensor, True) == 0
    assert solve(f(1), sensor, False) == 1
    for p, signal in ((f(0), True), (f(1), False)):
        try:
            solve(p, Sensor("exact", f(1), f(0)), signal)
        except ValueError:
            continue
        raise AssertionError("不可发生的观测需要显式报错")
