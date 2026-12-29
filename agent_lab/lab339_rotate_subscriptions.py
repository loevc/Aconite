"""LAB-339 每轮只允许几次查询，怎样保证队尾窗口也能收到通知？

batch 是顺序固定的窗口队列。cursor 指向本轮第一个窗口，空队列只允许 0，
否则必须是合法零基下标。budget 是本轮允许调用 poll 的次数，非负。
两者都必须是整数，排除 bool。先验证，非法时抛 ValueError，不调用 poll。

从 cursor 开始沿环依次检查，直到用完预算或走完一圈。每次传入 32 项 tuple，
可跨队尾，只有本圈剩余不足 32 项才缩短。空队列或零预算时不调用 poll。
内容相同的窗口也要分别处理。poll 遵守 LAB-338 契约，异常原样上抛。

返回 (下轮起点, 事件 tuple)。起点是最后检查位置的下一位，未检查则保持原值。
把 poll 返回的批内下标换成原队列下标，保留扫描顺序与状态，不修改 seen。
提示：像 Go 的环形缓冲区一样，先在纸上给窗口标号，区分批内位置与队列位置。
复盘：如果只根据最后一次 changed 推进游标，连续安静的窗口会造成什么问题？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .answer_signals import READER, Subscription

HOOK = "rotate_subscriptions"
Events = tuple[tuple[int, str], ...]


def solve(batch: tuple[Subscription, ...], cursor: int, budget: int,
          poll: Callable[[tuple[Subscription, ...]], Events]) -> tuple[int, Events]:
    raise NotImplementedError("TODO LAB-339")


def check():
    items = tuple(Subscription(READER, 3, 7, i) for i in range(70))
    poll = Mock(return_value=())
    for batch, cursor, budget in (((), 1, 0), (items, -1, 1), (items, 70, 0),
                                  (items, True, 1), (items, 1.0, 1), (items, 0, -1),
                                  (items, 0, False), ((), 0, 1.5)):
        try:
            solve(batch, cursor, budget, poll)
        except ValueError:
            pass
        else:
            raise AssertionError("先验证游标和查询预算")
    assert solve((), 0, 2, poll) == (0, ())
    assert solve(items, 17, 0, poll) == (17, ())
    poll.assert_not_called()
    poll = Mock(side_effect=[((4, "stale"), (5, "changed")), ((0, "reset"),)])
    assert solve(items, 65, 2, poll) == (59, ((69, "stale"), (0, "changed"), (27, "reset")))
    assert poll.call_args_list == [call(items[65:] + items[:27]), call(items[27:59])]
    poll = Mock(side_effect=[(), ((0, "changed"),)])
    assert solve(items[:33], 1, 8, poll) == (1, ((0, "changed"),))
    assert poll.call_args_list == [call(items[1:33]), call(items[:1])]
    twins = (items[0],) * 2
    poll = Mock(return_value=((0, "changed"), (1, "changed")))
    assert solve(twins, 1, 1, poll) == (1, ((1, "changed"), (0, "changed")))
    poll.assert_called_once_with(twins)
    failure = TimeoutError("第二批超时")
    poll = Mock(side_effect=[(), failure])
    try:
        solve(items, 0, 3, poll)
    except TimeoutError as exc:
        assert exc is failure and poll.call_count == 2
    else:
        raise AssertionError("查询失败不能返回部分进度")
