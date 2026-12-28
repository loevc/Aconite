"""LAB-315 长查询只发起一次，等待期间如何安排心跳与结算？

外部查询已经发出。start 是当前非负整数时刻，period 是正整数心跳间隔，
都排除 bool，非法时先抛 ValueError。首次心跳在 start + period，以后按固定间隔。

1. 当前时刻已达到租约到期时刻时直接返回 expired。否则调用 wait_until(boundary)，
   boundary 为下一次心跳与当前到期时刻中较早者。它只等待原查询，包含右端点。
   None 表示等到边界仍无结果。Arrival.at 是本地收到结果的时刻，必须是当前时刻
   到 boundary 之间的整数（含两端，排除 bool），否则抛 ValueError。
2. 时刻相同时，租约到期优先于回执，回执优先于心跳。到期则返回 expired，
   不结算也不续租。有效回执调用一次 commit(当前租约, 收到时刻, reply)，
   原样返回结算结果。不能把 reply.ended 当作本地接收时刻。
3. 心跳时调用 renew(当前租约, 心跳时刻)，返回 None 就以 fenced 结束，否则
   用返回的可信租约进入下一轮。续租可保持原值，回调保证有固定的持有上限。
   回调异常原样传播。不要实际睡眠、轮询数据库或重新发送工具请求。

提示：类比 Go select，先明确同一时刻的事件优先级，避免由分支选择顺序决定权限。
复盘：即使心跳刚成功，为什么提交回执仍需 LAB-313 的事务内复核？
"""

from collections.abc import Callable
from dataclasses import replace
from unittest.mock import Mock, call

from .evidence_journal import PROBE_INTENT, PROBE_RESULT, CallResult
from .wake_workers import Arrival, WakeLease

HOOK = "watch_wakeup"


def solve(lease: WakeLease, start: int, period: int, wait_until: Callable[[int], Arrival | None],
          renew: Callable[[WakeLease, int], WakeLease | None],
          commit: Callable[[WakeLease, int, CallResult], str]) -> str:
    raise NotImplementedError("TODO LAB-315")


def check():
    old = WakeLease(PROBE_INTENT, "甲", 1, 37)
    fresh = replace(old, expires=40)
    forbidden = Mock(side_effect=AssertionError("不应再调用"))
    for start, period in ((-1, 2), (True, 2), (30, False), (30, 0), (30, -1), (30, 2.5)):
        try:
            solve(old, start, period, forbidden, forbidden, forbidden)
        except ValueError:
            continue
        raise AssertionError("非法时间参数")
    assert solve(old, 37, 2, forbidden, forbidden, forbidden) == "expired"
    for event in (None, Arrival(37, PROBE_RESULT)):
        wait = Mock(side_effect=[event])
        assert solve(old, 32, 5, wait, forbidden, forbidden) == "expired"
        wait.assert_called_once_with(37)
    for tick in (32, 34, 35):
        commit = Mock(return_value="mismatch")
        wait = Mock(side_effect=[Arrival(tick, PROBE_RESULT)])
        assert solve(old, 32, 3, wait, forbidden, commit) == "mismatch"
        commit.assert_called_once_with(old, tick, PROBE_RESULT)
    ops = Mock()
    ops.wait.side_effect = [None, None, Arrival(39, PROBE_RESULT)]
    ops.renew.side_effect = [fresh, fresh]
    ops.commit.return_value = "settled"
    assert solve(old, 32, 3, ops.wait, ops.renew, ops.commit) == "settled"
    assert ops.mock_calls == [call.wait(35), call.renew(old, 35), call.wait(38), call.renew(fresh, 38),
                              call.wait(40), call.commit(fresh, 39, PROBE_RESULT)]
    assert solve(old, 32, 3, Mock(side_effect=[None]), Mock(return_value=None), forbidden) == "fenced"
    for tick in (34, 39, 37.5, True):
        try:
            solve(old, 32, 3, Mock(side_effect=[None, Arrival(tick, PROBE_RESULT)]),
                  Mock(side_effect=[fresh]), forbidden)
        except ValueError:
            continue
        raise AssertionError("接收时刻越界")
    error = OSError("查询断开")
    try:
        solve(old, 32, 3, Mock(side_effect=error), forbidden, forbidden)
    except OSError as exc:
        assert exc is error
    else:
        raise AssertionError("不能吞掉等待异常")
