"""LAB-215 同一轮多卷巡检，怎样隔离批次超时？

timers 已按到期顺序去重。groups 已按 213 分批，恰好覆盖所有 sample。
先按批次顺序逐个调用 collect(group) 一次，返回 214 核对后的完整字典。
只有 collect 的 TimeoutError 视为该批所有卷失败，继续后续批次。其余异常传播。
收齐后按 timers 原顺序逐个调用 advance(timer, span)，采样传该卷结果，
失败或 review 传 None，回调根据动作决定走失败分支还是读缓存。
原样收集返回值为 Step 元组。advance 的任何异常都传播。不重试、不修改输入。

提示：像 Java 批量查询后的结果回填，分清采集顺序和业务处理顺序。
复盘：若把整个循环包进一个超时捕获块，后续租户的任务会怎样？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .disk_alarm import Alarm, SAFE, SOON, Wake
from .disk_horizon import Horizon
from .fleet import A, B, C, D, FRESH, Batches
from .patrol import Step, Timer

HOOK = "fleet_tick"


def solve(timers: tuple[Timer, ...], groups: Batches,
          collect: Callable[[tuple[Timer, ...]], dict[str, Horizon | None]],
          advance: Callable[[Timer, Horizon | None], Step]) -> tuple[Step, ...]:
    raise NotImplementedError("TODO LAB-215")


def check():
    groups = ((B, FRESH), (C,), (D,))
    steps = tuple(Step(Alarm(), 0, Wake(i, "sample"), "none") for i in range(20, 24))
    flow = Mock()
    flow.collect.side_effect = [{"b": SOON, "a": None}, TimeoutError(), {"d": SAFE}]
    flow.advance.side_effect = steps
    assert solve((B, C, D, FRESH), groups, flow.collect, flow.advance) == steps
    assert flow.mock_calls == [call.collect(g) for g in groups] + [
        call.advance(B, SOON), call.advance(C, None), call.advance(D, SAFE), call.advance(FRESH, None)]
    unused = Mock(side_effect=AssertionError)
    assert solve((), (), unused, unused) == ()
    advance = Mock(return_value=steps[0])
    assert solve((A,), (), unused, advance) == steps[:1]
    advance.assert_called_once_with(A, None)
    for error, read, apply in ((ValueError, Mock(side_effect=ValueError), unused),
                               (TimeoutError, Mock(return_value={"b": SAFE}), Mock(side_effect=TimeoutError))):
        try:
            solve((B,), ((B,),), read, apply)
        except error:
            continue
        raise AssertionError("异常被错误吞掉")
