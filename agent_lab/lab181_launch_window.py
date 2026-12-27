"""LAB-181 补查发得太早也会失败。

所有时间均为整数毫秒。最早在 now 发起，固定 report 时刻回答。
成功耗时在 [fastest, slowest] 内，到达时读数年龄在 [0, lag] 内，
二者可任意组合，允许命中调用前的缓存。失败最晚在 slowest 时超时。
求保证按时到达且成功读数在回答时年龄不超过 limit 的全部启动时刻。
返回闭区间 (最早, 最晚)，无解返回 None。按时到达含等号，limit 非负。
耗时正且有序，lag 非负。常数时间计算，忽略费用和成功率。

提示：类比 Go context 的截止时间。分别考虑最早命中旧缓存和最慢得到响应。
复盘：如果工具保证每次都重新采样，哪些耗时与年龄组合将不再可能？
"""

from .timed_refresh import DIRECT, MIRROR, RELAY, Route

HOOK = "launch_window"


def solve(route: Route, now: int, report: int, limit: int) -> tuple[int, int] | None:
    raise NotImplementedError("TODO LAB-181")


def check():
    assert solve(DIRECT, 110, 130, 10) == (116, 123)
    assert solve(DIRECT, 110, 130, 3) == (123, 123)
    assert solve(RELAY, 110, 130, 3) is None
    assert solve(MIRROR, 127, 130, 10) == (127, 128)
    assert solve(MIRROR, 129, 130, 100) is None
    exact = Route("sync", 2, 2, 0, 1, 100)
    assert solve(exact, 0, 10**15, 0) == (10**15 - 2, 10**15 - 2)
    assert solve(exact, 9, 8, 100) is None
