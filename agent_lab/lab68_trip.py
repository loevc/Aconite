"""LAB-68 · 失败过多时暂停调用，避免故障扩散。

samples 是多个工具的乱序审计结果，每项代表一次独立请求。只统计目标工具在
(now - window, now] 内的 success 和 failure，denied 不计入分母。
有效请求至少 minimum 次且失败占比大于等于三分之二时返回 True，否则 False。
window 和 minimum 都是正整数。同秒可有多个请求，不合并。
提示　类比 Go 服务按下游分别统计指标。比较比例时想想整数交叉相乘。
复盘　若把拒绝计为失败，熔断器会如何影响自己的恢复？
"""

from .breaker import Sample

HOOK = "trip"


def solve(samples: tuple[Sample, ...], tool: str, now: int, window: int, minimum: int) -> bool:
    raise NotImplementedError("TODO LAB-68")


def check():
    bad = Sample("a", 9, "failure")
    good = Sample("a", 10, "success")
    rows = (good, bad, Sample("a", 5, "success"), Sample("a", 7, "denied"),
            Sample("b", 9, "success"), Sample("a", 11, "success"), bad)
    assert solve(rows, "a", 10, 5, 3) is True, "恰好达标"
    assert solve(rows, "a", 10, 5, 4) is False, "拒绝不凑数"
    assert solve(rows, "a", 10, 6, 3) is False, "扩大窗口后比率下降"
    assert solve((bad, good, Sample("b", 9, "failure")), "a", 10, 4, 2) is False
    assert solve((bad,), "a", 9, 1, 1) is True
    assert solve((), "b", 1, 1, 1) is False
