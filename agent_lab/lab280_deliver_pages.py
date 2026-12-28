"""LAB-280 发送途中报告更新，Agent 能确认多少页已经送达？

revision 是用户确认的报告版本，messages 是按序准备好的正文。模拟通道提供原子操作
send_if_current(revision, number, body)，一次完成版本、撤销检查与该页发送尝试。
按原顺序从第 1 页开始，每页最多调用一次，始终使用原版本和原正文。

sent 表示该页已确认。stale 表示版本过期，cancelled 表示已撤销，两者均未发送该页。
unknown 表示结果不明，可能已发送。遇到这三种状态立即停止，返回 SendResult，
confirmed 只统计连续确认的页数，status 保留停止原因。全部确认或没有页面时返回
状态 done。未知回执抛 ValueError，通道异常原样传播。不得自动重试或改用新版。

提示：类比 Go 客户端的条件写入，把已确认的进度与已经发起的请求次数分开记录。
复盘：如果先查询版本，再调用无条件发送，两次调用之间可能发生什么？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .localized_report import SendResult

HOOK = "deliver_pages"


def solve(revision: int, messages: tuple[str, ...],
          send_if_current: Callable[[int, int, str], str]) -> SendResult:
    raise NotImplementedError("TODO LAB-280")


def check():
    pages = ("甲", "甲", "乙")
    calls = [call(9, 1, "甲"), call(9, 2, "甲"), call(9, 3, "乙")]
    for receipts, expected in (
        ((), SendResult(0, "done")),
        (("sent", "sent", "sent"), SendResult(3, "done")),
        (("stale",), SendResult(0, "stale")),
        (("sent", "stale"), SendResult(1, "stale")),
        (("sent", "unknown"), SendResult(1, "unknown")),
        (("sent", "sent", "cancelled"), SendResult(2, "cancelled")),
    ):
        send = Mock(side_effect=receipts)
        result = solve(9, pages if receipts else (), send)
        assert result == expected and type(result.confirmed) is int
        assert send.call_args_list == calls[:len(receipts)]
    failure = RuntimeError("通道中断")
    for bad in ("pending", failure):
        send = Mock(side_effect=["sent", bad])
        try:
            solve(9, pages, send)
        except (ValueError, RuntimeError) as error:
            assert error is failure if bad is failure else isinstance(error, ValueError)
            assert send.call_args_list == calls[:2]
            continue
        raise AssertionError("异常或未知状态必须中止发送")
