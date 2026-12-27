"""LAB-213 让多个磁盘卷共用一次采集。

timers 已由 210 排序去重。只为 sample 发起采集，review 使用缓存且无需路由。
同一租户且同一采集器的任务可合并，按该范围内的输入顺序每 limit 条切一批，
尾批可不满。所有批次按各自第一条任务在原输入中的位置排序。保留原 Timer。
limit 必须是正整数（拒绝 bool）。任一 sample 缺路由或 limit 非法，抛 ValueError。
不修改输入。没有采样时返回空元组。

提示：类比 Java 批量查询。范围交错出现时，按范围依次输出所有批次会改变顺序吗？
复盘：采集器地址相同是否足以证明两个请求可以合并？
"""

from .fleet import A, B, C, D, E, FRESH, ROUTES, Batches, Endpoint
from .patrol import Timer

HOOK = "collector_batches"


def solve(timers: tuple[Timer, ...], routes: dict[str, Endpoint], limit: int) -> Batches:
    raise NotImplementedError("TODO LAB-213")


def check():
    tasks = (B, C, D, FRESH, E)
    assert solve(tasks, ROUTES, 2) == ((B, FRESH), (C,), (D,), (E,))
    assert solve(tasks, ROUTES, 1) == tuple((t,) for t in tasks)
    assert solve((A,), {}, 2) == ()
    assert solve((B, A, E), ROUTES, 2) == ((B, E),)
    for items, limit in (((), 0), ((), True), ((), -1), ((A, B), 1)):
        try:
            solve(items, {}, limit)
        except ValueError:
            continue
        raise AssertionError("批量上限或路由不合法")
