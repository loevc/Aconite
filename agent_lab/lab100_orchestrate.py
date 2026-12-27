"""LAB-100 · 写出诊断 Agent 的主循环。

prices 是本工单获准使用的工具及正整数费用，budget 是非负点数。初始没有观察。
每轮调用 plan(按成功顺序排列的 Event 元组, 当前余额, 仍未尝试的工具名 frozenset)。
若返回 None，停止并返回 None。否则得到 (规则下标, Finding)。supported 时返回
下标；pending 时仅对第一项缺失工具调用 probe，再按新状态做下一轮规划。
plan 已保证缺项可用且可负担。probe 返回 Event 表示成功，None 表示超时。
两种结果都消耗该工具的费用和本次调用机会。超时不添加观察。禁止改写 prices。
即使余额为零或没有工具也要做最后一次规划，已有证据可能足够。无需自己拼报告。
提示　类比 Go worker 循环。把执行尝试和成功事件分开存，找出每次迭代都减少的量。
复盘　如果超时后再次尝试同一个工具，需要额外引入哪些预算和幂等约束？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .casework import Finding
from .runtime import Event

HOOK = "orchestrate"
Planner = Callable[[tuple[Event, ...], int, frozenset[str]], tuple[int, Finding] | None]


def solve(prices: dict[str, int], budget: int, plan: Planner,
          probe: Callable[[str], Event | None]) -> int | None:
    raise NotImplementedError("TODO LAB-100")


def check():
    prices = {"a": 2, "b": 1, "c": 3}
    a, c = Event("a", "ok"), Event("c", "")
    plan = Mock(side_effect=[
        (0, Finding("pending", ("a", "b"), ())),
        (0, Finding("pending", ("b",), ())),
        (2, Finding("pending", ("c",), ())),
        (2, Finding("supported", (), (1, 2))),
    ])
    probe = Mock(side_effect=[a, None, c])
    assert solve(prices, 6, plan, probe) == 2, "超时后改变目标"
    assert prices == {"a": 2, "b": 1, "c": 3}
    assert probe.call_args_list == [call("a"), call("b"), call("c")]
    assert plan.call_args_list == [
        call((), 6, frozenset("abc")), call((a,), 4, frozenset("bc")),
        call((a,), 3, frozenset("c")), call((a, c), 0, frozenset()),
    ], "失败扣费但不增加引用"
    stop = Mock(return_value=None)
    unused = Mock(side_effect=AssertionError("没有可行目标，不能调用工具"))
    assert solve({}, 0, stop, unused) is None
    stop.assert_called_once_with((), 0, frozenset())
    fast = Mock(side_effect=[(0, Finding("pending", ("a",), ())), (0, Finding("supported", (), (1,)))])
    result = solve(prices, 4, fast, Mock(return_value=a))
    assert type(result) is int and result == 0, "规则下标零也是有效结果"
