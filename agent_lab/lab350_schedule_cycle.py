"""LAB-350 综合练习：调度计划发布冲突后，怎样重新计算？

实现一个有界的调度循环。attempts 为允许的发布总次数，整数 1 到 8，
排除 bool。非法时先抛 ValueError，不能调用任何回调。三个回调由框架绑定：

load() 在同一读事务中取得 (版本号, LAB-347 完整快照)，返回时已释放读锁。
advance(快照.pending) 调用 LAB-346，返回本次调度结果，其中只有新增隔离键。
publish(版本号, 快照.parked, 本次结果) 用 LAB-349 和 348 尝试提交并返回 bool。

每次尝试依次调用上述三个回调各一次，待查为空也要发布，以清除过期记录。
成功立即返回已提交的新版本号（旧版本加一）。只有显式 False 表示版本冲突，
尚有次数时重新加载并重新计算，不复用旧结果。耗尽返回 None。回调异常
原样上抛，不自行等待或补偿外部调用。回调返回值可信。

提示：类比 Java 的乐观锁重试，区分每次尝试的局部状态和总次数上限。
复盘：本题联练中 E 已确认完成。如果下游已执行但本地确认失败，谁负责去重？
每次 advance 的执行预算独立，整个循环最多能发起多少次下游调用？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .notice_schedule import NoticeSlot, NoticeTick

HOOK = "schedule_cycle"
Load = Callable[[], tuple[int, NoticeTick]]
Advance = Callable[[tuple[NoticeSlot, ...]], NoticeTick]
Publish = Callable[[int, tuple[tuple[str, str], ...], NoticeTick], bool]


def solve(load: Load, advance: Advance, publish: Publish, attempts: int) -> int | None:
    raise NotImplementedError("TODO LAB-350")


def check():
    a, b, c = (("r", token) for token in "ABC")
    first = NoticeTick((NoticeSlot(a, 1),), (b,))
    latest = NoticeTick((NoticeSlot(c, 8),), (b, a))
    isolated = NoticeTick((), (a,))
    empty = NoticeTick((), ())
    unused = Mock()
    for bad in (-1, 0, 9, True, 2.0):
        try:
            solve(unused, unused, unused, bad)
        except ValueError:
            unused.assert_not_called()
        else:
            raise AssertionError("先校验发布次数")
    load = Mock(side_effect=[(2, first), (11, latest)])
    advance = Mock(side_effect=[isolated, empty])
    publish = Mock(side_effect=[False, True])
    assert solve(load, advance, publish, 8) == 12
    assert load.call_count == 2
    assert advance.call_args_list == [call(first.pending), call(latest.pending)]
    assert publish.call_args_list == [call(2, (b,), isolated), call(11, (b, a), empty)]
    for count in (1, 3, 8):
        load, advance, publish = Mock(return_value=(0, empty)), Mock(return_value=empty), Mock(return_value=False)
        assert solve(load, advance, publish, count) is None
        assert load.call_count == advance.call_count == publish.call_count == count
    for i in range(3):
        callbacks = [Mock(return_value=(0, empty)), Mock(return_value=empty), Mock(return_value=True)]
        error = TimeoutError("回调超时")
        callbacks[i].side_effect = error
        try:
            solve(*callbacks, 3)
        except TimeoutError as exc:
            assert exc is error and [fn.call_count for fn in callbacks] == [int(j <= i) for j in range(3)]
        else:
            raise AssertionError("回调异常不能当作版本冲突")
