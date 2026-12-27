"""LAB-187 哪些工具可用状态能产生这条完整日志？

工具全集最多八项。计划非空且无重复，按顺序调用，首次成功立即停止，全部超时也结束。
一次请求内每个工具状态固定，在线必成功，离线必超时。未调用的工具状态未知。
只接受合法完整日志，计划含未知工具、次序错误、提前中断、成功后又调用均返回 ()。
返回所有可能的在线工具集合，每个用 frozenset 表示。按集合内名字排序后的元组
做字典序升序排列，外层返回 tuple。已知全离线是一种有效状态。

提示：像审查 Go 的短路返回路径一样，先问代码能否到达日志末尾。
复盘：只记录已执行调用时，为何不能把备用服务的缺失值填成 False？
"""

from .partial_logs import Attempt

HOOK = "compatible_states"


def solve(tools: frozenset[str], plan: tuple[str, ...],
          attempts: tuple[Attempt, ...]) -> tuple[frozenset[str], ...]:
    raise NotImplementedError("TODO LAB-187")


def check():
    tools = frozenset("ab")
    plan = ("a", "b")
    hit, miss, backup = Attempt("a", True), Attempt("a", False), Attempt("b", True)
    assert solve(tools, plan, (hit,)) == (frozenset("a"), tools)
    assert solve(tools, plan, (miss, backup)) == (frozenset("b"),)
    assert solve(tools, plan, (miss, Attempt("b", False))) == (frozenset(),)
    assert solve(tools, ("b",), (backup,)) == (tools, frozenset("b"))
    for invalid in ((), (miss,), (backup,), (hit, backup), (miss, miss)):
        assert solve(tools, plan, invalid) == ()
    assert solve(tools, ("a", "z"), (hit,)) == ()
