"""LAB-273 Agent 应该直接回答、分页、摘要，还是先追问？

limits 给出每条字节预算、最多消息数及是否允许删减。full 和 minimum 是无页码的
全文及必要内容字节数。输入合法，0 < minimum <= full，至少允许一条消息。
全文可直接发送时返回 direct。必要内容也放不下时返回 stop。两者均无需试算。
其余情况优先保留全文。允许多条时用 probe("pages") 试算完整分页，返回正整数页数
或 None（无法分页）。页数符合上限则返回 pages。无法保留全文时，若未获删减许可，
返回 ask；否则调用 probe("summary") 生成单条摘要（保证返回 1），返回 summary。
每种方案至多试算一次，禁止多余调用。试算异常原样传播，不能视为用户允许降级。

提示：类似 Go 的惰性回调。先看哪些条件只靠元数据即可判断，再决定是否调用规划器。
复盘：为什么仅允许一条消息并不意味着用户同意删除细节？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .localized_report import Delivery

HOOK = "plan_delivery"


def solve(limits: Delivery, full: int, minimum: int, probe: Callable[[str], int | None]) -> str:
    raise NotImplementedError("TODO LAB-273")


def check():
    for limits, results, answer, order in (
        (Delivery(80, 2, True), (), "direct", ()),
        (Delivery(39, 3, True), (), "stop", ()),
        (Delivery(40, 1, False), (), "ask", ()),
        (Delivery(40, 1, True), (1,), "summary", ("summary",)),
        (Delivery(70, 2, True), (2,), "pages", ("pages",)),
        (Delivery(70, 2, False), (3,), "ask", ("pages",)),
        (Delivery(70, 2, True), (3, 1), "summary", ("pages", "summary")),
        (Delivery(60, 4, True), (None, 1), "summary", ("pages", "summary")),
    ):
        probe = Mock(side_effect=results)
        assert solve(limits, 80, 40, probe) == answer, limits
        assert probe.call_args_list == [call(kind) for kind in order], limits
    failure = RuntimeError("规划失败")
    probe = Mock(side_effect=failure)
    try:
        solve(Delivery(60, 2, True), 80, 40, probe)
    except RuntimeError as error:
        assert error is failure
        probe.assert_called_once_with("pages")
        return
    raise AssertionError("试算异常必须传播")
