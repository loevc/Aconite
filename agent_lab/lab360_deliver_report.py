"""LAB-360 模型生成对账摘要时加入了新读者，旧稿还能发吗？

为一个固定共享会话完成一次有界交付。attempts 是允许的生成次数，整数 1 到 3，
排除 bool。非法先抛 ValueError，不调用回调。所有回调均为同步、可信的教学接口。

每轮调用一次 load()，返回 None 表示已撤权，立即返回 "revoked"。否则返回
ReportSnapshot，版本号绑定账本、收件人和授权，report 是 LAB-359 筛选后的内容。
若 report.items 为空，返回 "empty"，不生成，不发送，也不推断全库没有异常。

将本轮 report 交给 render 一次。用同一快照的 revision 和原样草稿调用一次
deliver_if_current。该网关原子核对版本并交付，True 表示成功，返回 "sent"。
只有 False 明确表示版本已变且未发送。此时丢弃草稿，尚有次数就重新加载
并重新生成，即使新旧报告内容相同。次数耗尽返回 "busy"，不额外加载。
任何异常原样上抛，尤其不能把发送超时当成未送达。不要记录或返回草稿正文。

提示：类比 Go 的条件写入，版本号必须来自生成所用的快照。复盘：如果发送
超时后实际已经送达，要支持安全重试，网关还需提供什么凭据？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .usage_report import ReportItem, ReportSnapshot, UsageReport

HOOK = "deliver_report"


def solve(load: Callable[[], ReportSnapshot | None], render: Callable[[UsageReport], str],
          deliver_if_current: Callable[[int, str], bool], attempts: int) -> str:
    raise NotImplementedError("TODO LAB-360")


def check():
    report = UsageReport((ReportItem("held", None, 5),), False)
    first = ReportSnapshot(2, report)
    later = ReportSnapshot(11, report)
    empty = ReportSnapshot(12, UsageReport((), False))
    unused = Mock()
    for bad in (0, 4, True, 2.0):
        try:
            solve(unused, unused, unused, bad)
        except ValueError:
            unused.assert_not_called()
        else:
            raise AssertionError("先检查生成次数上限")
    for snapshot, status in ((None, "revoked"), (empty, "empty")):
        load = Mock(return_value=snapshot)
        assert solve(load, unused, unused, 1) == status
        load.assert_called_once_with()
        unused.assert_not_called()
        send = Mock(return_value=False)
        assert solve(Mock(side_effect=[first, snapshot]), str, send, 2) == status
        send.assert_called_once_with(2, str(report))
    load = Mock(side_effect=[first, later])
    render = Mock(side_effect=["甲稿", "乙稿"])
    send = Mock(side_effect=[False, True])
    assert solve(load, render, send, 3) == "sent"
    assert render.call_args_list == [call(report), call(report)]
    assert send.call_args_list == [call(2, "甲稿"), call(11, "乙稿")]
    load = Mock(side_effect=[first, later])
    send = Mock(return_value=False)
    assert solve(load, str, send, 2) == "busy"
    assert load.call_count == send.call_count == 2
    for index in range(3):
        callbacks = [Mock(return_value=first), Mock(return_value="草稿"), Mock(return_value=True)]
        error = TimeoutError("结果未知")
        callbacks[index].side_effect = error
        try:
            solve(*callbacks, 3)
        except TimeoutError as exc:
            assert exc is error and [cb.call_count for cb in callbacks] == [int(i <= index) for i in range(3)]
        else:
            raise AssertionError("异常必须传播，不能默认重发")
