"""LAB-128 · 补齐缺项并在交付时复核版本。

required 非空且唯一。kept 是 LAB-127 的可复用子集，目标为 target。
先检查非负余额 budget 能否覆盖所有缺项，每项一点。不够则返回 ()，
不触发任何回调。按 required 顺序只对缺项调用 read(tool) 各一次。
若读到别的工具或版本，立即返回 ()，不继续调用。

补齐后按 required 顺序组装 batch，调用 judge(batch, required) 一次。
只有 accept 才调用 current() 一次复核，若仍为 target 则返回 batch。
其他情况都返回 ()。缓存全命中也要判定和复核。两次检查免费。
提示　类比 Go 中提交前校验资源版本，明确哪些分支必须停止产生调用。
复盘　版本在复核后仍可能改变，报告应该说明它对应哪个时刻？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .consistency import Reading, Version
from .runtime import Event

HOOK = "fill_reads"
Batch = tuple[Reading, ...]


def solve(required: tuple[str, ...], kept: Batch, target: Version, budget: int,
          read: Callable[[str], Reading], current: Callable[[], Version],
          judge: Callable[[Batch, tuple[str, ...]], str]) -> Batch:
    raise NotImplementedError("TODO LAB-128")


def check():
    v, changed = Version("x", "b", 1), Version("x", "b", 2)
    tools = ("a", "b", "c")
    batch = tuple(Reading(v, Event(t, "ok")) for t in tools)
    a, b, c = batch
    for kept, budget, replies, verdict, final, wanted, names, judged, checked in (
        ((b,), 2, (a, c), "accept", v, batch, "ac", True, True),
        ((b,), 1, (), "accept", v, (), "", False, False),
        ((b,), 2, (c,), "accept", v, (), "a", False, False),
        ((b,), 2, (Reading(changed, a.event),), "accept", v, (), "a", False, False),
        (batch, 0, (), "accept", changed, (), "", True, True),
        (batch, 0, (), "accept", v, batch, "", True, True),
        ((a, b), 3, (c,), "retry", v, (), "c", True, False),
    ):
        trace = Mock()
        trace.read.side_effect = replies
        trace.current.return_value = final
        trace.judge.return_value = verdict
        assert solve(tools, kept, v, budget, trace.read, trace.current, trace.judge) == wanted
        expected = [call.read(t) for t in names]
        if judged:
            expected.append(call.judge(batch, tools))
        if checked:
            expected.append(call.current())
        assert trace.mock_calls == expected, f"预期回调顺序 {expected}"
