"""LAB-343 一批通知中有的确认、有的超时，如何只重试必要的部分？

调用方把 LAB-342 的窗口事件与查询时的窗口绑定，给每批分配唯一 batch_id。
本题处理同一批的全部或部分通知，批内每个窗口只出现一次。输入已验证。
current 是本次投递期间固定的在线窗口快照，token 唯一。按原通知顺序，
只给 token、who、epoch、version 都匹配的窗口调用一次 send(原通知)。
seen 变化不影响窗口身份。已关闭或换身份的通知直接丢弃。

send 只传递内部调度信号，不发送回答正文。返回 True 表示已确认，
False 表示暂拒，TimeoutError 表示结果未知。对后两者保留原通知并继续
处理后续窗口，最终按原顺序返回待重试 tuple。其他异常原样传播。
不在函数里重试，不修改巡检进度。目标为平均线性时间。

提示：类比 Java 消息消费者逐条确认。接收端用 (batch_id, token) 去重，
所以重试不能分配新批次。复盘：若发送方收到确认前崩溃，只有内存里的
待重试名单足够吗？接收端重启后又需要保存什么？
"""

from collections.abc import Callable
from dataclasses import replace
from unittest.mock import Mock, call

from .answer_signals import READER, Subscription
from .subscription_queue import SubscriptionWindow, SweepNotice

HOOK = "deliver_notices"
Batch = tuple[SweepNotice, ...]


def solve(batch: Batch, current: tuple[SubscriptionWindow, ...],
          send: Callable[[SweepNotice], bool]) -> Batch:
    raise NotImplementedError("TODO LAB-343")


def check():
    base = Subscription(READER, 3, 7, 0)
    a, b, c, d = (SubscriptionWindow(t, base) for t in "ABCD")
    batch = tuple(SweepNotice("r1", w, status) for w, status in
                  ((b, "reset"), (d, "changed"), (a, "stale"), (c, "changed")))
    live = (c, a, replace(b, sub=replace(base, seen=4)), d)
    send = Mock(side_effect=[TimeoutError(), True, False, True])
    retry = solve(batch, live, send)
    assert retry == (batch[0], batch[2])
    assert send.call_args_list == [call(n) for n in batch]
    send = Mock(return_value=True)
    assert solve(retry, live, send) == ()
    assert send.call_args_list == [call(batch[0]), call(batch[2])]
    send = Mock()
    assert solve((), live, send) == ()
    assert solve(batch, (), send) == ()
    for change in (replace(base, epoch=4), replace(base, version=8),
                   replace(base, who=replace(READER, viewer="乙")),
                   replace(base, who=replace(READER, tenant="南")),
                   replace(base, who=replace(READER, ticket="T8"))):
        assert solve(batch, (replace(b, sub=change),), send) == ()
    send.assert_not_called()
    failure = RuntimeError("通道配置错误")
    send = Mock(side_effect=failure)
    try:
        solve(batch, live, send)
    except RuntimeError as exc:
        assert exc is failure
        send.assert_called_once_with(batch[0])
    else:
        raise AssertionError("不得吞掉非超时异常")
