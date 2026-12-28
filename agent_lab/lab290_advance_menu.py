"""LAB-290 一条含糊回复被投递两次，Agent 还有几次追问机会？

一次处理一条回复，返回 (新 MenuState, 动作)。输入状态合法，open 时 remaining 为正。
按以下顺序处理：

1. 菜单已关闭或 menu_id 不匹配，返回原状态和 ignore，不解析。
2. 已见相同 message_id 时，原文相同则同样忽略，原文不同抛 ValueError，不解析。
3. 新消息只调用一次 parse(reply.text)。每条新消息都追加到 seen 末尾并扣一次剩余机会。
   cancel 关闭为 cancelled，动作 cancel。有效编号 1..len(menu.shown) 关闭为 selected，
   动作为该整数。最后一次机会也可以成功选择或取消。
4. clarify 或超出菜单范围的合法语法编号，有剩余则保持 open 并返回 ask，否则
   关闭为 exhausted，动作 stop。解析器只允许返回上述两种字符串和 1..9 整数，
   bool 或其他结果抛 ValueError。异常原样传播。不得修改输入或读取正文。

提示：像处理 Go 消息队列回调一样，区分重复投递与用户再次发送相同文字。
复盘：若在解析之前就扣次数，旧菜单的迟到回复会怎样影响新菜单？
"""

from collections.abc import Callable
from unittest.mock import Mock

from .page_inbox import DISK, NETWORK, MenuReply, MenuState, ReadingMenu

HOOK = "advance_menu"


def solve(menu: ReadingMenu, state: MenuState, reply: MenuReply,
          parse: Callable[[str], int | str]) -> tuple[MenuState, int | str]:
    raise NotImplementedError("TODO LAB-290")


def check():
    menu = ReadingMenu("m", (DISK.bookmark, NETWORK.bookmark))
    a = MenuReply("m", "1", "不确定")
    b = MenuReply("m", "2", "选2")
    start = MenuState(2)
    waiting = MenuState(1, (a,))
    parse = Mock(return_value="clarify")
    assert solve(menu, start, a, parse) == (waiting, "ask")
    parse.assert_called_once_with(a.text)
    for value, status, action in (("clarify", "exhausted", "stop"), (3, "exhausted", "stop"),
                                  (2, "selected", 2), ("cancel", "cancelled", "cancel")):
        text = {"clarify": a.text, 3: "选3", 2: "选2", "cancel": "取消"}[value]
        second = MenuReply("m", "2", text)
        closed = MenuState(0, (a, second), status)
        assert solve(menu, waiting, second, Mock(return_value=value)) == (closed, action)
        unused = Mock()
        assert solve(menu, closed, MenuReply("m", "3", "选1"), unused) == (closed, "ignore")
        unused.assert_not_called()
    assert solve(menu, start, b, Mock(return_value=2)) == (MenuState(1, (b,), "selected"), 2)
    unused = Mock()
    for reply in (a, MenuReply("old", "1", "改口")):
        assert solve(menu, waiting, reply, unused) == (waiting, "ignore")
    for reply, parser in ((MenuReply("m", "1", "改口"), unused), (b, Mock(return_value=True)),
                          (b, Mock(return_value=10)), (b, Mock(return_value="unknown"))):
        try:
            solve(menu, waiting, reply, parser)
        except ValueError:
            continue
        raise AssertionError("同号异文或解析器越界必须拒绝")
    unused.assert_not_called()
