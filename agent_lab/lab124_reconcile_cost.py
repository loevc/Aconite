"""LAB-124 · 对账计划、调用日志和上下文。

计划中的每项 cost 按毫秒归入唯一一类。未调用计入 saved，已调用但
未写入计入 discarded，已写入计入 published。结果等待写入的时间免费。
三份输入分别按作业 key 去核对，各自不得重复。调用必须有计划，写入必须
有调用。发现任一矛盾就抛 ValueError。无需校验顺序、撤销时刻或排期。
提示　类比 Go 中用 map 按业务主键对账，多次调用同一工具仍是不同作业。
复盘　假设工具支持中途终止，现有日志还缺什么字段才能精确计费？
"""

from .scheduler import Job
from .withdrawal import Cost, Delivery

HOOK = "reconcile_cost"


def solve(plan: tuple[Delivery, ...], attempts: tuple[str, ...], published: tuple[str, ...]) -> Cost:
    raise NotImplementedError("TODO LAB-124")


def check():
    plan = tuple(Delivery(Job(k, "X", "logs", 0, 10, cost), 0, 20)
                 for k, cost in (("a", 2), ("b", 3), ("c", 7)))
    assert solve((), (), ()) == Cost(0, 0, 0)
    assert solve(plan, (), ()) == Cost(12, 0, 0)
    assert solve(plan, ("b", "a"), ("b",)) == Cost(7, 2, 3)
    assert solve(plan, ("a", "c"), ("c", "a")) == Cost(3, 0, 9)
    for args in ((plan + plan[:1], (), ()), (plan, ("z",), ()), (plan, ("a",), ("b",)),
                 (plan, ("a", "a"), ()), (plan, ("a",), ("a", "a"))):
        try:
            solve(*args)
        except ValueError:
            continue
        raise AssertionError("重复或缺少上游记录时拒绝对账")
