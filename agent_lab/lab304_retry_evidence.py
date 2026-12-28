"""LAB-304 核验结果同样是 None，什么时候允许重试？

只处理一项 Check，成本为正整数。budget、retries、start、deadline、width 都必须
为非负整数且排除 bool，width > 0，deadline >= start。参数错误先抛 ValueError。
无授权或非只读返回 denied。所有出口返回 RetryResult，只有 ok 携带 Finding，
remaining 为余额，starts 按时间记录实际发起时刻，未调用时为空元组。

首次从 start 开始。每次发起前先检查余额能否支付 check.cost，再看能否在 deadline
之前或恰好在该时刻完成整个窗口。分别以 budget、deadline 停止，未发起不计费。
每次调用一次 exchange(从 1 开始的序号, 本次起点, 起点 + width)，扣一次成本。
回调负责分配唯一调用编号并执行 LAB-303，返回可信 AttemptResult。异常原样传播。

* outcome 是 Finding 就返回 ok，包括 kind 为 timeout 的真实诊断记录。
* outcome 为 conflict 返回 conflict。outcome 为 None 且 matched 为真表示明确撤回，
  返回 withdrawn。以上情况均不重试。
* 只有无匹配回执允许重试。retries 表示首次之外的额外次数。用完立即返回 exhausted，
  优先于下一轮的余额和时间检查。否则在本轮窗口结束后等待 1、2、4、8、8……个
  逻辑时间单位再发起，间隔每次翻倍、封顶 8。不实际睡眠，不修改输入。

提示：类比 Go RPC 的 deadline 和重试次数，别把没有响应当成工具明确撤回。
复盘：如果退避从调用起点算起，两个尝试的接收窗口可能怎样重叠？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .report_verdict import AttemptResult, Check, Finding, PROBE, RetryResult

HOOK = "retry_evidence"


def solve(check: Check, budget: int, retries: int, start: int, deadline: int, width: int,
          exchange: Callable[[int, int, int], AttemptResult]) -> RetryResult:
    raise NotImplementedError("TODO LAB-304")


def check():
    silent = AttemptResult(False, None)
    timeout = Finding("t7", "probe", "timeout")
    forbidden = Mock(side_effect=AssertionError("不应发起调用"))
    for args in ((-1, 1, 0, 5, 2), (3, True, 0, 5, 2), (3, 1, -1, 5, 2),
                 (3, 1, 2, 1, 2), (3, 1, 0, 5, 0), (3, 1, 0, 5.5, 2)):
        try:
            solve(PROBE, *args, forbidden)
        except ValueError:
            continue
        raise AssertionError("无效预算或时间参数")
    for flags in (dict(allowed=False), dict(read_only=False)):
        tool = Check("x", PROBE.target, 1, **flags)
        assert solve(tool, 4, 1, 0, 5, 2, forbidden) == RetryResult("denied", None, 4, ())
    assert solve(PROBE, 1, 1, 0, 0, 2, forbidden) == RetryResult("budget", None, 1, ())
    assert solve(PROBE, 4, 1, 0, 1, 2, forbidden) == RetryResult("deadline", None, 4, ())
    for outcome, status in ((None, "withdrawn"), ("conflict", "conflict"), (timeout, "ok")):
        exchange = Mock(side_effect=[silent, AttemptResult(True, outcome)])
        result = solve(PROBE, 8, 3, 4, 11, 3, exchange)
        assert result == RetryResult(status, timeout if status == "ok" else None, 4, (4, 8))
        assert exchange.call_args_list == [call(1, 4, 7), call(2, 8, 11)]
    for budget, retries, end, reason in ((2, 0, 2, "exhausted"), (2, 1, 2, "budget"), (5, 1, 4, "deadline")):
        exchange = Mock(side_effect=[silent])
        assert solve(PROBE, budget, retries, 0, end, 2, exchange) == RetryResult(reason, None, budget - 2, (0,))
    exchange = Mock(side_effect=[silent] * 5 + [AttemptResult(True, PROBE.target)])
    assert solve(PROBE, 12, 5, 0, 29, 1, exchange) == RetryResult("ok", PROBE.target, 0, (0, 2, 5, 10, 19, 28))
    error = TimeoutError("回调异常")
    try:
        solve(PROBE, 4, 1, 0, 8, 2, Mock(side_effect=error))
    except TimeoutError as exc:
        assert exc is error
    else:
        raise AssertionError("异常不能被当作无回执")
