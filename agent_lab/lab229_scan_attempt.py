"""LAB-229 编排一次有预算的搜索尝试。

0 <= offset <= total。已到末尾时直接返回 done。否则调用 charge()，拒绝时返回
denied。获准后调用 probe() 得到新 Cursor，原样交给 persist，写入成功返回 saved，
版本冲突返回 stale。每个回调至多一次，任何异常原样抛出，不补偿、不在本层重试。
假设每个回调都可能执行完副作用后才抛异常。

提示：类似 Go 里一组有顺序约束的回调，先画出每个错误出口前已经发生的动作。
复盘：为什么 persist 返回 False 时不能再次使用同一笔扣费？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .plan_scan import Cursor

HOOK = "scan_attempt"


def solve(offset: int, total: int, charge: Callable[[], bool], probe: Callable[[], Cursor],
          persist: Callable[[Cursor], bool]) -> str:
    raise NotImplementedError("TODO LAB-229")


def check():
    candidate = Cursor(3, ((0, 0), (2, 2)))
    chain = [call.charge(), call.probe(), call.persist(candidate)]
    for offset, allow, saved, expected, count in (
        (3, True, True, "done", 0), (2, False, True, "denied", 1),
        (2, True, False, "stale", 3), (2, True, True, "saved", 3),
    ):
        ops = Mock()
        ops.charge.return_value = allow
        ops.probe.return_value = candidate
        ops.persist.return_value = saved
        assert solve(offset, 3, ops.charge, ops.probe, ops.persist) == expected
        assert ops.mock_calls == chain[:count]
    for index, name in enumerate(("charge", "probe", "persist")):
        ops = Mock()
        ops.charge.return_value = True
        ops.probe.return_value = candidate
        fault = TimeoutError(name)
        getattr(ops, name).side_effect = fault
        try:
            solve(2, 3, ops.charge, ops.probe, ops.persist)
        except TimeoutError as exc:
            assert exc is fault and ops.mock_calls == chain[:index + 1]
            continue
        raise AssertionError("中断必须向上传播")
