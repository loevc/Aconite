"""LAB-378 一个分片超时，如何继续执行并保留其他分片的补查证据？

windows 已核验，来源唯一。limit_us 和 budget 为可信非负整数，costs 是
当前可用的正整数报价。计划可能过时。发出任何调用前检查 plan.sources
不重复，均存在于清单和报价表。plan.cost 必须为整数（排除 bool），等于
当前合计且不超过预算。任一不符抛 ValueError。reduction 只用于预测。

按计划顺序逐个调用 probe(source, limit_us)，每个只查一次，发出即计费。
仅 probe 抛 TimeoutError 时将来源记入 timeouts，继续下一项。返回的
ThresholdCount 必须匹配对应来源和阈值，阈值必须为整数且排除 bool。
错配的来源或阈值直接记入 rejected，不调用合并函数。

对匹配的回复调用 LAB-377 的 refine(window, (reply,))。仅 refine 抛
ValueError 时将来源记入 rejected 并继续。其他异常原样传播。失败的分片
保留原值，成功的使用合并结果。禁止重试或修改输入。

返回 ProbeOutcome，windows 保持清单顺序，spent 为实际花费，timeouts
和 rejected 各按调用顺序记录请求的来源。空计划不发调用。
提示：类比 Go 逐个调用只读 RPC，把调用错误和结果校验错误分开处理。
复盘：如果只给成功调用计费，连续超时的工具会怎样影响真实成本？
"""

from collections.abc import Callable
from dataclasses import replace
from unittest.mock import Mock, call

from .latency_metrics import LatencyBand, ProbeOutcome, ProbePlan, ShardWindow, ThresholdCount

HOOK = "execute_latency_plan"


def solve(windows: tuple[ShardWindow, ...], plan: ProbePlan, limit_us: int,
          costs: dict[str, int], budget: int, probe: Callable, refine: Callable) -> ProbeOutcome:
    raise NotImplementedError("TODO LAB-378")


def check():
    rows = tuple(ShardWindow(name, 3) for name in "abcdef")
    costs = dict.fromkeys("abcde", 1)
    plan = ProbePlan(tuple("edcba"), 5, 15)
    a = ThresholdCount("a", 1, 2)
    c = ThresholdCount("c", 1, 4)
    updated = replace(rows[0], bands=(LatencyBand(1, 2), LatencyBand(None, 1)))
    for bad in (True, 1.0, 2):
        probe = Mock(side_effect=[TimeoutError(), a, c, ThresholdCount("b", bad, 1), a])
        refine = Mock(side_effect=[ValueError("越界"), updated])
        result = solve(rows, plan, 1, costs, 6, probe, refine)
        assert result == ProbeOutcome((updated, *rows[1:]), 5, ("e",), ("d", "c", "b"))
        assert probe.call_args_list == [call(s, 1) for s in plan.sources]
        assert refine.call_args_list == [call(rows[2], (c,)), call(rows[0], (a,))]
    unused = Mock(side_effect=AssertionError("预检失败前不得调用"))
    assert solve(rows, ProbePlan(), 1, costs, 0, unused, unused) == ProbeOutcome(rows, 0)
    for sources, price in (("aa", 2), ("af", 2), ("ax", 2), ("ab", 1),
                           ("a", True), ("a", 1.0), ("abc", 3)):
        try:
            solve(rows, ProbePlan(tuple(sources), price), 1, {**costs, "x": 1}, 2, unused, unused)
        except ValueError:
            continue
        raise AssertionError("计划必须在首个调用前通过完整校验")
    for error in (TimeoutError(), ValueError()):
        probe = Mock(return_value=a, side_effect=error if isinstance(error, ValueError) else None)
        try:
            solve(rows, ProbePlan(("a",), 1), 1, costs, 1, probe, Mock(side_effect=error))
        except Exception as exc:
            assert exc is error
        else:
            raise AssertionError("不要吞掉另一个阶段的同类异常")
