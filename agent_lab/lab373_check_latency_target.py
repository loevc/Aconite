"""LAB-373 用户问 P95 是否达标，只允许补查一次，你会问工具什么？

source 唯一标识采样窗口，bands 与 interval 分别是 LAB-371 和 LAB-372
在同一份样本上的可信输出。目标为该百分位耗时不超过 limit_us。
先校验 limit_us 是非负整数（排除 bool），否则抛 ValueError。

interval 为 None 时返回 "no_data"。整个区间满足目标时返回 "met"，
整个区间都超过目标时返回 "breach"。这些情况禁止调用工具。注意下界
不包含、上界包含，首桶可以包含零，尾桶可能没有有限上界。

只有无法裁决时才调用一次 probe(source, limit_us)，读取不超过阈值的
累计次数。TimeoutError 返回 "unknown"，不重试，其他异常原样上抛。
返回的 ThresholdCount 必须对应同一 source 和相同整数阈值。count 必须是
整数，且至少为目标桶之前的累计次数，至多为包含目标桶在内的累计次数。
上述整数均排除 bool。任何不符返回 "review"，即使该数值看起来足以裁决。
可信计数达到 interval.rank 时返回 "met"，否则返回 "breach"。

提示：类比 Go 的短路求值，先列出不需要发 RPC 的分支。
复盘：为什么来自下一个窗口的精确计数仍然不能用来回答本次提问？
"""

from collections.abc import Callable
from dataclasses import replace
from unittest.mock import Mock

from .latency_metrics import LatencyBand, PercentileRange, ThresholdCount

HOOK = "check_latency_target"


def solve(source: str, bands: tuple[LatencyBand, ...], interval: PercentileRange | None,
          limit_us: int, probe: Callable[[str, int], ThresholdCount]) -> str:
    raise NotImplementedError("TODO LAB-373")


def check():
    bands = (LatencyBand(10, 4), LatencyBand(20, 3), LatencyBand(None, 2))
    mid = PercentileRange(6, 10, 20)
    first = PercentileRange(1, None, 10)
    tail = PercentileRange(9, 20, None)
    skip = Mock(side_effect=AssertionError("不需要补查"))
    assert solve("w", (LatencyBand(None, 0),), None, 5, skip) == "no_data"
    for interval, limit, expected in ((mid, 10, "breach"), (mid, 20, "met"),
                                      (tail, 19, "breach"), (first, 12, "met")):
        assert solve("w", bands, interval, limit, skip) == expected
    for interval, limit, count, expected in (
        (mid, 15, 4, "breach"), (mid, 15, 5, "breach"), (mid, 15, 6, "met"),
        (mid, 15, 7, "met"), (mid, 15, 3, "review"), (mid, 15, 8, "review"),
        (first, 0, 0, "breach"), (first, 0, True, "review"), (tail, 30, 9, "met"),
        (tail, 30, 10, "review"), (mid, 15, 6.0, "review"),
    ):
        probe = Mock(return_value=ThresholdCount("w", limit, count))
        assert solve("w", bands, interval, limit, probe) == expected
        probe.assert_called_once_with("w", limit)
    reply = ThresholdCount("w", 1, 2)
    for bad in (replace(reply, source="other"), replace(reply, limit_us=2),
                replace(reply, limit_us=True), replace(reply, limit_us=1.0)):
        assert solve("w", bands, first, 1, Mock(return_value=bad)) == "review"
    timeout = Mock(side_effect=TimeoutError())
    assert solve("w", bands, mid, 15, timeout) == "unknown"
    timeout.assert_called_once_with("w", 15)
    error = RuntimeError("工具不可用")
    try:
        solve("w", bands, mid, 15, Mock(side_effect=error))
    except RuntimeError as exc:
        assert exc is error
    else:
        raise AssertionError("非超时异常必须上抛")
    for bad in (-1, True, 1.0):
        try:
            solve("w", (LatencyBand(None, 0),), None, bad, skip)
        except ValueError:
            continue
        raise AssertionError("必须先检查目标阈值")
