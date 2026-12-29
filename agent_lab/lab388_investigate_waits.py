"""LAB-388 等待证据缺报时，如何边查边判断何时停止？

holders、reports、target_bp 沿用 LAB-387。costs 为可信的正整数报价，
仅有报价的来源允许查询。budget 须为非负整数，排除 bool，非法时在
任何调用前抛 ValueError。先调用一次 assess(holders, reports, target_bp)
取得 WaitCoverage，预算为零也要判断。

只有 verdict 为 unknown 才能继续。从最新 missing 中选本轮尚未尝试、
有报价且余额足够的请求。优先 outside_query_ms / 价格 最大者，精确
比较，比例相同时按 holders 原序。没有候选就停止，保留最新判断。
这是逐次选择的教学策略，不保证全局最优。

调用 fetch(request_id) 即扣费。仅 fetch 抛 TimeoutError 时记录超时，
不生成回执、不重新评估，继续选择其他候选。成功返回 WaitEvidence 时，
在原回执元组末尾追加 (request_id, evidence)，立即调用一次 assess 重新
判断，包括花完预算时。其余异常原样传播。不得重试或修改输入。

返回 WaitInvestigation，保留最后一次 coverage、总花费、按调用顺序的
全部 attempted、超时编号 timeouts 和包含初始记录的完整 reports。
提示：类比 Go 请求调度，分开维护缺报集合和本轮尝试记录。
复盘：超时后把该请求记作零等待，会如何影响覆盖率上界？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .pool_trace import HolderTime, WaitCoverage, WaitEvidence, WaitInvestigation

HOOK = "investigate_waits"


def solve(holders: tuple[HolderTime, ...], reports: tuple[tuple[str, WaitEvidence], ...],
          target_bp: int, costs: dict[str, int], budget: int,
          assess: Callable, fetch: Callable) -> WaitInvestigation:
    raise NotImplementedError("TODO LAB-388")


def check():
    rows = tuple(HolderTime(k, n, 0, n) for k, n in (("z", 6), ("b", 4), ("a", 2)))
    known = (("a", WaitEvidence(1, 1, 0, 0)),)
    before = WaitCoverage("unknown", 12, 1, 11, ("z", "b"))
    after = WaitCoverage("unknown", 12, 5, 11, ("z",))
    reply = WaitEvidence(4, 0, 0, 0)
    updated = (*known, ("b", reply))
    costs = {"a": 1, "b": 2, "z": 3}
    assess = Mock(side_effect=[before, after])
    fetch = Mock(side_effect=[TimeoutError(), reply])
    result = solve(rows, known, 5000, costs, 5, assess, fetch)
    assert result == WaitInvestigation(after, 5, ("z", "b"), ("z",), updated)
    assert fetch.call_args_list == [call("z"), call("b")]
    assert assess.call_args_list == [call(rows, known, 5000), call(rows, updated, 5000)]
    for prices, cap in ((costs, 2), ({"b": 2}, 9)):
        result = solve(rows, known, 5000, prices, cap, Mock(side_effect=[before, after]), Mock(return_value=reply))
        assert result == WaitInvestigation(after, 2, ("b",), (), updated)
    unused = Mock(side_effect=AssertionError("不应调用"))
    met = WaitCoverage("met", 12, 5, 11, ("z",))
    assert solve(rows, updated, 4000, costs, 9, Mock(return_value=met), unused) == (
        WaitInvestigation(met, 0, (), (), updated))
    assert solve(rows, known, 5000, costs, 0, Mock(return_value=before), unused).coverage == before
    n = 10**18
    big = (HolderTime("x", 2*n+1, 0, 2*n+1), HolderTime("y", n+1, 0, n+1))
    missing = WaitCoverage("unknown", 3*n+2, 0, 3*n+2, ("x", "y"))
    timed = Mock(side_effect=TimeoutError())
    assert solve(big, (), 5000, {"x": 2, "y": 1}, 2, Mock(return_value=missing), timed).attempted == ("y",)
    for cap in (-1, True, 1.0):
        try:
            solve(rows, known, 5000, costs, cap, unused, unused)
        except ValueError:
            continue
        raise AssertionError("应先校验预算")
