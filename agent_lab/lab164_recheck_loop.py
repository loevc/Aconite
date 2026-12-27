"""LAB-164 · 在真实返回与预期不同的情况下重新规划。

propose(已知事实, 剩余工具元组, 剩余预算) 给出当前可负担的计划。
每轮先询问一次，包括预算或工具耗尽后。返回 () 表示已满足，None
表示无可行路径。两者都应停止，返回当前事实 frozenset。
否则仅执行计划中的第一项 invoke(工具名)，返回本次实际取得的事实子集。
合入实际结果，扣掉工具全价，移除该工具，保留其他工具原顺序，重新询问。
空结果同样收费，同一工具只调用一次。计划保证合法，工具名唯一。
提示　类比 Go 的控制循环，期望状态与实际观测分开保存。
复盘　一次联合查询只得到部分数据，原计划中的其余工具是否仍然最优？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .recheck import Probe

HOOK = "recheck_loop"
Facts = frozenset[str]
Tools = tuple[Probe, ...]
Planner = Callable[[Facts, Tools, int], tuple[str, ...] | None]


def solve(known: Facts, tools: Tools, budget: int, propose: Planner,
          invoke: Callable[[str], Facts]) -> Facts:
    raise NotImplementedError("TODO LAB-164")


def check():
    x, y, z = (Probe("x", 2, frozenset("ab")), Probe("y", 2, frozenset("c")),
               Probe("z", 1, frozenset("bd")))
    before = frozenset("f")
    trace = Mock()
    trace.plan.side_effect = [("x", "y"), ("z",), None]
    trace.invoke.side_effect = [frozenset("a"), frozenset()]
    assert solve(before, (y, x, z), 4, trace.plan, trace.invoke) == frozenset("af")
    assert trace.mock_calls == [
        call.plan(before, (y, x, z), 4), call.invoke("x"),
        call.plan(frozenset("af"), (y, z), 2), call.invoke("z"),
        call.plan(frozenset("af"), (y,), 1)]
    trace = Mock()
    trace.plan.side_effect = [("y",), ()]
    trace.invoke.return_value = frozenset("c")
    result = solve(before, (y,), 2, trace.plan, trace.invoke)
    assert isinstance(result, frozenset) and result == frozenset("cf")
    trace.plan.assert_called_with(result, (), 0)
    assert solve(before, (), 0, Mock(return_value=None), Mock()) == before
