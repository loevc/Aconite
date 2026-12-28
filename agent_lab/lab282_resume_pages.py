"""LAB-282 续发时如何复用从 1 开始编号的发送器？

key 指向原报告中结果不明的一页，它之前的页面已确认。messages 是未改动的完整正文。
outcome 是 LAB-281 查询结果。sent 跳过该页，not_sent 从该页开始。unknown 或
mismatch 时不调用任何回调，返回之前已确认的页数及原状态。其他结果抛 ValueError。
页码必须是 1 到总页数内的整数，排除 bool，否则抛 ValueError。

有剩余正文时仅调用一次 deliver(原版本, 剩余正文元组, 适配后的发送回调)。
deliver 遵循 LAB-280 契约，向回调传入版本、从 1 开始的相对页码与正文。回调须以
原交付编号、版本和绝对页码构造 PageKey，调用 send(key, body) 并原样返回通道状态。
把相对确认数换算为累计确认数，保留停止原因。没有剩余正文时直接返回全部确认和 done。
deliver 和 send 的异常原样传播，不自动重试。假设新尝试前原通道已给出最终未发送证明，
或已确认旧页成功。版本与授权由通道在每次发送时重新检查。

提示：类似 Go 的闭包适配器，先画出原页码、切片下标和局部页码三列。
复盘：正文相同的两页，能否用正文查找位置来恢复页码？
"""

from collections.abc import Callable
from dataclasses import replace
from unittest.mock import Mock, call

from .localized_report import PageKey, SendResult

HOOK = "resume_pages"
Deliver = Callable[[int, tuple[str, ...], Callable[[int, int, str], str]], SendResult]


def solve(key: PageKey, messages: tuple[str, ...], outcome: str,
          deliver: Deliver, send: Callable[[PageKey, str], str]) -> SendResult:
    raise NotImplementedError("TODO LAB-282")


def check():
    key = PageKey("job", 7, 2)
    pages = ("甲", "乙", "乙", "丙")
    for outcome, start, suffix in (("sent", 3, ("乙", "丙")), ("not_sent", 2, ("乙", "乙", "丙"))):
        def script(revision, batch, attempt):
            assert revision == 7 and batch == suffix
            assert attempt(7, 1, batch[0]) == "sent"
            assert attempt(7, 2, batch[1]) == "unknown"
            return SendResult(1, "unknown")

        deliver = Mock(side_effect=script)
        send = Mock(side_effect=["sent", "unknown"])
        assert solve(key, pages, outcome, deliver, send) == SendResult(start, "unknown")
        deliver.assert_called_once()
        assert send.call_args_list == [call(replace(key, number=start + i), suffix[i]) for i in range(2)]
    deliver, send = Mock(), Mock()
    for status in ("unknown", "mismatch"):
        assert solve(key, pages, status, deliver, send) == SendResult(1, status)
    assert solve(replace(key, number=4), pages, "sent", deliver, send) == SendResult(4, "done")
    for number, outcome in ((0, "sent"), (5, "sent"), (True, "sent"), (1, "pending")):
        try:
            solve(replace(key, number=number), pages, outcome, deliver, send)
        except ValueError:
            continue
        raise AssertionError("非法页码或查询状态必须拒绝")
    deliver.assert_not_called()
    send.assert_not_called()
    failure = RuntimeError("发送中断")
    deliver = Mock(side_effect=failure)
    try:
        solve(key, pages, "sent", deliver, send)
    except RuntimeError as error:
        assert error is failure
        deliver.assert_called_once()
        send.assert_not_called()
        return
    raise AssertionError("发送器异常必须传播")
