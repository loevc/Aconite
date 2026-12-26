"""LAB-69 · 熔断冷却结束后只允许一个恢复探测。

state 是合法快照。until 为 None 表示健康，返回 call。否则 now 严格小于
until 时返回 block。冷却结束后，如果已有探测且 now 严格小于 expires，
仍返回 block。没有探测或租约已到期则返回 probe，由运行时占位。
probe 和 expires 总是成对出现。时间从 0 开始，0 也是有效的冷却截止时间。
提示　想象在 Java synchronized 方法里读取快照再做一次准入决策。
复盘　两个进程拿到同一份旧快照时，为什么只靠这个纯函数还挡不住并发探测？
"""

from .breaker import Circuit

HOOK = "admit"


def solve(state: Circuit, now: int) -> str:
    raise NotImplementedError("TODO LAB-69")


def check():
    assert solve(Circuit(), 0) == "call"
    assert solve(Circuit(0), 0) == "probe", "不要把零当作 None"
    assert solve(Circuit(8), 7) == "block"
    assert solve(Circuit(8), 8) == "probe"
    busy = Circuit(8, "x", 12)
    assert solve(busy, 11) == "block", "已有有效探测"
    assert solve(busy, 12) == "probe", "租约边界"
    assert solve(busy, 19) == "probe"
