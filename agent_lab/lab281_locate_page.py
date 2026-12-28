"""LAB-281 页发送超时后，如何查明原请求的结果？

key 标识一次交付中的具体报告版本和页码，重试查询必须沿用完整原键。
最多调用 lookup(key) budget 次。None 表示暂时查不到，pending 表示处理中，
二者都允许继续查询。预算耗尽返回 unknown。回执键不匹配立即返回 mismatch，
优先于状态解释。匹配时 sent 或 not_sent 是终态，立即返回原状态。
匹配但状态未知抛 ValueError，查询异常原样传播。不要等待真实时间或执行发送。
budget 必须是非负整数，排除 bool，否则抛 ValueError。零预算不调用查询。

提示：类比 Java 异步工单查询，索引尚未更新和明确的失败回执能支持不同的结论。
复盘：如果同一版本同一页交付了两次，为什么只按版本和页码查回执可能误判？
"""

from collections.abc import Callable
from dataclasses import replace
from unittest.mock import Mock, call

from .localized_report import PageKey, PageReceipt

HOOK = "locate_page"


def solve(key: PageKey, budget: int, lookup: Callable[[PageKey], PageReceipt | None]) -> str:
    raise NotImplementedError("TODO LAB-281")


def check():
    key = PageKey("x", 8, 3)
    sent = PageReceipt(key, "sent")
    pending = PageReceipt(key, "pending")
    for budget, replies, expected in (
        (0, (), "unknown"), (2, (None, pending), "unknown"), (1, (None,), "unknown"),
        (4, (None, pending, sent), "sent"), (3, (replace(sent, status="not_sent"),), "not_sent"),
        (2, (PageReceipt(replace(key, delivery="y"), "sent"),), "mismatch"),
        (3, (pending, PageReceipt(replace(key, revision=7), "pending")), "mismatch"),
        (2, (PageReceipt(replace(key, number=4), "invalid"),), "mismatch"),
    ):
        lookup = Mock(side_effect=replies)
        assert solve(key, budget, lookup) == expected
        assert lookup.call_args_list == [call(key)] * len(replies)
    for budget in (-1, True, 1.5, 3):
        lookup = Mock(return_value=PageReceipt(key, "invalid"))
        try:
            solve(key, budget, lookup)
        except ValueError:
            assert lookup.call_count == int(budget == 3)
            continue
        raise AssertionError("无效预算或未知状态必须拒绝")
    failure = RuntimeError("查询失败")
    lookup = Mock(side_effect=failure)
    try:
        solve(key, 3, lookup)
    except RuntimeError as error:
        assert error is failure
        lookup.assert_called_once_with(key)
        return
    raise AssertionError("查询错误必须传播")
