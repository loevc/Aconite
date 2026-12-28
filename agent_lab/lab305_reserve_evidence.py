"""LAB-305 网关检查可以重试几次，才不会挤掉后面的独立探针？

plan 是已通过 LAB-302 预检的非空只读计划，允许多项。每个 Check 成本为正整数。
budget、start、deadline、width 必须是非负整数，排除 bool，另要求 width > 0、
deadline >= start，违反时在回调前抛 ValueError。

每项至少要有一次调用费用和一个完整窗口。总费用不够返回 budget，时间不够返回
deadline，费用优先。两种情况均不调用回调，余额与时刻保持原值，finding 为 None。

若可行，给首项之外的每项预留一次费用和一个 width。只调用一次
run_head(首项, 局部预算, start, 局部绝对截止时刻, width)，重试次数已由运行时绑定。
它遵循 LAB-304，返回可信 RetryResult，至少发起一次，异常原样传播。

返回 StepResult，继承首项的 status 与 finding。remaining 是全局余额，包含预留部分
及首项未使用的费用；next_start 为最后一次实际尝试的窗口结束时刻，含已经发生的退避。
所有窗口都占满 width。不要计入未发生的等待，不执行尾项，下一轮将重新规划。

提示：类比 Go 的父子 context，注意传给子任务的是绝对截止时刻。预留费用尚未消费。
复盘：局部返回 budget 时，为什么全局账户还可能有余额？
"""

from collections.abc import Callable
from unittest.mock import Mock

from .report_verdict import AUDIT, MIRROR, PROBE, Check, RetryResult, StepResult

HOOK = "reserve_evidence"


def solve(plan: tuple[Check, ...], budget: int, start: int, deadline: int, width: int,
          run_head: Callable[[Check, int, int, int, int], RetryResult]) -> StepResult:
    raise NotImplementedError("TODO LAB-305")


def check():
    forbidden = Mock(side_effect=AssertionError("不可启动首项"))
    pair = (MIRROR, PROBE)
    for args in ((True, 0, 10, 2), (-1, 0, 9, 1), (4, -1, 9, 1), (4, 3, 2, 1),
                 (4, 0, 9.5, 1), (4, 0, 10, 0), (4, 0, 10, True)):
        try:
            solve(pair, *args, forbidden)
        except ValueError:
            continue
        raise AssertionError("无效的资源参数")
    assert solve(pair, 2, 8, 8, 3, forbidden) == StepResult("budget", None, 2, 8)
    assert solve(pair, 3, 8, 13, 3, forbidden) == StepResult("deadline", None, 3, 8)
    run = Mock(return_value=RetryResult("ok", MIRROR.target, 0, (8,)))
    assert solve(pair, 3, 8, 14, 3, run) == StepResult("ok", MIRROR.target, 2, 11)
    run.assert_called_once_with(MIRROR, 1, 8, 11, 3)
    run = Mock(return_value=RetryResult("withdrawn", None, 2, (5, 10)))
    assert solve((PROBE, AUDIT, MIRROR), 12, 5, 30, 4, run) == StepResult("withdrawn", None, 8, 14)
    run.assert_called_once_with(PROBE, 6, 5, 22, 4)
    run = Mock(return_value=RetryResult("deadline", None, 3, (10,)))
    assert solve((PROBE,), 5, 10, 20, 5, run) == StepResult("deadline", None, 3, 15)
    run.assert_called_once_with(PROBE, 5, 10, 20, 5)
    error = OSError("回执通道异常")
    try:
        solve(pair, 5, 0, 10, 2, Mock(side_effect=error))
    except OSError as exc:
        assert exc is error
    else:
        raise AssertionError("回调异常必须传播")
