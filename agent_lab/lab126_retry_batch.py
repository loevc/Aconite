"""LAB-126 · 在预算内重读整批工具。

required 非空，每轮调用 fetch() 一次，固定消耗 len(required) 点。
budget 为非负整数。仅当能付整轮费用时才发起读取，随后恰好调用一次
judge(batch, required)。accept 立即返回该批，retry 丢弃该批后继续，
reject 或其他未知判定立即返回空元组。预算不足也返回空元组。
不得合并多轮结果。单题用脚本回调，联练接入 LAB-125。
提示　想想 Go 的重试循环该在何时扣费，失败读取也消耗资源。
复盘　持续写入的主机可能让这种策略一直读不到一致结果，应该如何降级？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .consistency import Reading, Version
from .runtime import Event

HOOK = "retry_batch"
Batch = tuple[Reading, ...]


def solve(required: tuple[str, ...], budget: int, fetch: Callable[[], Batch],
          judge: Callable[[Batch, tuple[str, ...]], str]) -> Batch:
    raise NotImplementedError("TODO LAB-126")


def check():
    required = ("a", "b")
    batches = [tuple(Reading(Version("x", "boot", n), Event(t, "ok")) for t in required)
               for n in range(3)]
    for points, verdicts, expected in (
        (1, [], ()), (3, ["retry"], ()), (4, ["retry", "accept"], batches[1]),
        (6, ["retry", "retry", "accept"], batches[2]), (6, ["accept"], batches[0]),
        (6, ["reject"], ()), (6, ["unexpected"], ()), (4, ["retry", "retry"], ()),
    ):
        fetch, judge = Mock(side_effect=batches), Mock(side_effect=verdicts)
        assert solve(required, points, fetch, judge) == expected, f"预算 {points}，判定 {verdicts}"
        assert fetch.call_args_list == [call()] * len(verdicts)
        assert judge.call_args_list == [call(b, required) for b in batches[:len(verdicts)]]
