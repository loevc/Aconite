"""LAB-310 原调用尚无结果，怎样限次核对并响应其他恢复者的提交？

只核对原 ticket，不执行工具。start、deadline、limit 是非负整数，排除 bool，
deadline >= start，否则在调用回调前抛 ValueError。limit 是本轮最多查询远程结果
的次数。逻辑时刻从 start 开始，不实际等待。返回 PollResult，times 只记录远程查询时刻。

每次准备查询时依次检查：
1. 次数用完返回 limit，到达或超过 deadline 返回 deadline。两者均把当前计划查询
   时刻保存到 resume_at，不调用回调。其他出口 resume_at 均为 None。
2. 调用一次 current() 读取最新登记。若缺失或任一字段与 ticket 不同，返回 reload，
   留给调用方重新回放日志。即使 token 相同也要核对整个登记。
3. 调用一次 poll(ticket, 当前时刻)，返回 (LAB-309 结算状态, 服务端建议的最早时刻)。
   settled 返回 settled，stale 返回 reload，mismatch 返回 review。其他未知状态抛
   ValueError。只有 unknown 可以继续。建议为 None 或非负整数绝对时刻。
   两次查询至少相隔 2 刻，且不得早于建议时刻。回调异常原样传播。

提示：类比 Go 定时任务。每次唤醒先检查本地状态，外部查询与本地提交之间仍可能有竞争。
复盘：为什么 reload 不代表对方一定成功？查询次数为什么不能计入工具的尝试次数？
"""

from collections.abc import Callable
from dataclasses import replace
from unittest.mock import Mock, call

from .evidence_journal import Intent, PollResult, PROBE_INTENT

HOOK = "poll_evidence"


def solve(ticket: Intent, start: int, deadline: int, limit: int,
          current: Callable[[], Intent | None],
          poll: Callable[[Intent, int], tuple[str, int | None]]) -> PollResult:
    raise NotImplementedError("TODO LAB-310")


def check():
    item = PROBE_INTENT
    forbidden = Mock(side_effect=AssertionError("不可继续核对"))
    for args in ((-1, 2, 1), (1, 0, 1), (1, True, 1), (0, 5, False), (0, 5, 1.5)):
        try:
            solve(item, *args, forbidden, forbidden)
        except ValueError:
            continue
        raise AssertionError("无效核对参数")
    assert solve(item, 30, 30, 0, forbidden, forbidden) == PollResult("limit", (), 30)
    assert solve(item, 30, 30, 2, forbidden, forbidden) == PollResult("deadline", (), 30)
    for other in (None, replace(item, opened=22), replace(item, token="new"), replace(item, cost=4)):
        assert solve(item, 30, 40, 1, Mock(return_value=other), forbidden) == PollResult("reload", ())

    ops = Mock()
    ops.current.return_value = item
    ops.poll.side_effect = [("unknown", 37), ("unknown", 31), ("settled", None)]
    assert solve(item, 30, 40, 3, ops.current, ops.poll) == PollResult("settled", (30, 37, 39))
    assert ops.mock_calls == [call.current(), call.poll(item, 30), call.current(), call.poll(item, 37),
                              call.current(), call.poll(item, 39)]
    for status, reason in (("mismatch", "review"), ("stale", "reload")):
        poll = Mock(side_effect=[(status, None)])
        assert solve(item, 30, 40, 3, Mock(return_value=item), poll) == PollResult(reason, (30,))
    for end, count, reason in ((32, 3, "deadline"), (32, 1, "limit"), (34, 1, "limit")):
        assert solve(item, 30, end, count, Mock(side_effect=[item]), Mock(side_effect=[("unknown", None)])) == (
            PollResult(reason, (30,), 32))
    assert solve(item, 30, 40, 3, Mock(side_effect=[item, None]), Mock(side_effect=[("unknown", 32)])) == (
        PollResult("reload", (30,)))
    try:
        solve(item, 30, 40, 1, Mock(return_value=item), Mock(return_value=("bad", None)))
    except ValueError:
        pass
    else:
        raise AssertionError("未知结算状态不能重试")
