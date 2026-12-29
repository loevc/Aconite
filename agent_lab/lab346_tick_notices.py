"""LAB-346 下游超时后，如何避免同一条通知持续占用执行名额？

实现一次调度，时间单位为虚拟秒。pending 中的 NoticeSlot 包含可信的
(batch_id, token)、最早执行时间 due、此前连续失败次数 failures。
key 不得重复。now、due 为非负整数，failures 为 0 到 3 的整数，limit 为
0 到 32 的整数，均排除 bool。先验证全部输入，非法时抛 ValueError，不调用 run。

按 due 升序，同一时刻保持输入顺序。只处理 due <= now 的前 limit 条，
每条调用一次 run(key)，包含失败在内均占一个名额。不要等待或在本次重试。
LAB-345 的 applied、done、missing 均从队列移除。retry 将失败次数加一，
前三次分别从 now 起推迟 2、4、8 秒，第四次移出队列，按执行顺序列入
parked 供人工核对。未知返回值抛 ValueError，run 异常原样传播。

返回 NoticeTick。pending 包含未执行项和重新安排的项，仍按 due 升序。
同一到期时间先放原有项，再放重试项，各自保持原有顺序或执行顺序。
parked 只包含本次隔离的 key。本题由调用方保存返回值，不读写数据库。

提示：类比 Java DelayQueue。先区分“允许重试的最早时间”和“实际拿到名额的时间”。
复盘：隔离后下游是否可能已经成功？人工补发时为什么要保留原键？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .notice_schedule import NoticeSlot, NoticeTick

HOOK = "tick_notices"
Key = tuple[str, str]


def solve(pending: tuple[NoticeSlot, ...], now: int, limit: int,
          run: Callable[[Key], str]) -> NoticeTick:
    raise NotImplementedError("TODO LAB-346")


def check():
    a, b, c, d = (("r", token) for token in "ABCD")
    slots = (NoticeSlot(c, 12), NoticeSlot(b, 3), NoticeSlot(a, 3), NoticeSlot(d, 10))
    run = Mock()
    ordered = (slots[1], slots[2], slots[3], slots[0])
    assert solve(slots, 10, 0, run) == NoticeTick(ordered, ())
    assert solve(slots, 2, 32, run) == NoticeTick(ordered, ())
    assert solve((), 0, 1, run) == NoticeTick((), ())
    run.assert_not_called()
    run = Mock(side_effect=["retry", "retry", "missing"])
    assert solve(slots, 10, 32, run) == NoticeTick((slots[0], NoticeSlot(b, 12, 1), NoticeSlot(a, 12, 1)), ())
    assert run.call_args_list == [call(b), call(a), call(d)]
    run = Mock(side_effect=["applied", "done"])
    assert solve(slots, 10, 2, run) == NoticeTick(ordered[2:], ())
    assert run.call_args_list == [call(b), call(a)]
    failed = (NoticeSlot(b, 1, 3), NoticeSlot(a, 1, 3), NoticeSlot(c, 2, 2), NoticeSlot(d, 3, 1))
    assert solve(failed, 9, 4, Mock(return_value="retry")) == NoticeTick(
        (NoticeSlot(d, 13, 2), NoticeSlot(c, 17, 3)), (b, a))

    def invalid(items, now, limit):
        callback = Mock()
        try:
            solve(items, now, limit, callback)
        except ValueError:
            callback.assert_not_called()
        else:
            raise AssertionError("先校验整份名单和调度参数")

    for bad in (-1, True, 1.5):
        invalid(slots, bad, 1)
        invalid(slots, 10, bad)
        invalid((slots[1], NoticeSlot(a, bad)), 10, 1)
        invalid((slots[1], NoticeSlot(a, 30, bad)), 10, 1)
    invalid(slots, 10, 33)
    invalid((slots[1], NoticeSlot(b, 30)), 10, 1)
    invalid((NoticeSlot(c, 40, 4),), 0, 0)
    for callback, error in ((Mock(return_value="unknown"), ValueError), (Mock(side_effect=OSError()), OSError)):
        try:
            solve(slots, 10, 2, callback)
        except error:
            callback.assert_called_once_with(b)
        else:
            raise AssertionError("回调异常或未知结果不能被静默忽略")
