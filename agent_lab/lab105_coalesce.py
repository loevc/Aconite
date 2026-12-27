"""LAB-105 · 合并日志读取，避免跨工单共享或扫描未授权的空隙。

每个 Request 已独立授权，authority 是运行时绑定的授权上下文 ID。仅当
authority、watermark 和 scope.service 都相同，且半开时间窗相交或相邻，
两个请求才可直接合并。合并关系允许传递，必须形成最大连通组。各自的 limit
留给后续结果分发，不影响分组。返回原始下标的元组组成的元组，组内按下标
升序，组间按各组最小下标升序。输入可能乱序，时间窗均非空。
提示　类比 Java 服务将一批 DAO 查询合并。嵌套区间可能让上一条的终点误导你。
复盘　如果两个工单来自同一个用户，为什么仍要检查授权上下文与快照？
"""

from dataclasses import replace

from .grouped import Request
from .logtool import Scope

HOOK = "coalesce"


def solve(requests: tuple[Request, ...]) -> tuple[tuple[int, ...], ...]:
    raise NotImplementedError("TODO LAB-105")


def check():
    def req(key, start, end):
        return Request(key, "job", 9, Scope("api", start, end, 2))

    a, b, c = req("a", 8, 10), req("b", 1, 8), req("c", 2, 3)
    rows = (a, req("gap", 12, 13), c, b, req("edge", 10, 11))
    assert solve(rows) == ((0, 2, 3, 4), (1,)), "相邻、嵌套和传递"
    extra = (replace(a, key="e", authority="other"), replace(a, key="f", watermark=8),
             replace(a, key="g", scope=Scope("db", 8, 10, 1)),
             replace(a, key="h", scope=Scope("api", 8, 10, 1)))
    assert solve((a,) + extra) == ((0, 4), (1,), (2,), (3,))
    assert solve(()) == ()
