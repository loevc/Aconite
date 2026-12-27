"""LAB-243 把失败草稿转成最少量的纠错反馈。

messages 是合法且编号唯一的可见消息。逐条按消息顺序输出 Issue，每项至多一个。
无对应引用报 missing，多条报 duplicate。仅一条时先检查 state 是否匹配，不符报 state。
状态相符才调用一次 matches(message, citation)，返回 False 报 content，否则不报错。
草稿含任何未知或非字符串编号时，最后只追加一次 Issue(None, "foreign")。
禁止把未知编号、正文或草稿参数放进反馈。输入只读，不自行实现 242 的定位校验。

提示：类似 Go 的批量表单校验，按可信字段表输出可定位的错误码。
复盘：直接把整份失败草稿作为纠错提示传回模型，可能带入哪些额外数据？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .citation_repair import EXTRA, GOOD, GUESS, HIDDEN, Issue, STATUS_CITE, STATUS_ONLY, WRONG
from .tool_receipts import Citation, Message

HOOK = "citation_issues"


def solve(messages: tuple[Message, ...], draft: tuple[Citation, ...],
          matches: Callable[[Message, Citation], bool]) -> tuple[Issue, ...]:
    raise NotImplementedError("TODO LAB-243")


def check():
    match = Mock(return_value=True)
    assert solve(STATUS_ONLY, GOOD[::-1], match) == ()
    assert match.call_args_list == [call(STATUS_ONLY[0], HIDDEN), call(STATUS_ONLY[1], STATUS_CITE)]
    match.reset_mock()
    bad = (WRONG, STATUS_CITE, EXTRA, Citation([], "ok"), EXTRA)
    assert solve(STATUS_ONLY, bad, match) == (Issue("r2", "missing"), Issue("r1", "duplicate"),
                                              Issue(None, "foreign"))
    match.assert_not_called()
    assert solve(STATUS_ONLY, GUESS, match) == (Issue("r2", "state"),)
    match.assert_called_once_with(STATUS_ONLY[1], STATUS_CITE)
    assert solve(STATUS_ONLY, (HIDDEN, WRONG), Mock(side_effect=[True, False])) == (Issue("r1", "content"),)
    assert solve((), (EXTRA,), match) == (Issue(None, "foreign"),)
