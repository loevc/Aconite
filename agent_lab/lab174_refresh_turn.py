"""LAB-174 目录变更后让模型重提计划。

从 start 版本出发，最多调用 limit 次 propose(展示版本)，包含首次。预算非正直接返回 None。
每次回调模拟一次模型提案与整批预检，返回 (判定, 当前版本, 本轮调用)。
execute 立即返回本轮调用，即使版本变化。reject 立即返回 None。
refresh 丢弃本轮，只有当前版本严格更新时才能用它重新提案。无进展或耗尽返回 None。
回调异常原样上抛。工具执行由外层负责。

提示：类比 Go 乐观锁重试，每次重读后都要重算写入内容。
复盘：为什么不能把旧请求的版本字段直接换成新版本？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .dialogue import Call

HOOK = "refresh_turn"


def solve(start: int, limit: int, propose: Callable[[int], tuple[str, int, tuple[Call, ...]]]
          ) -> tuple[Call, ...] | None:
    raise NotImplementedError("TODO LAB-174")


def check():
    stale = ("refresh", 8, (Call("a", "logs"),))
    ready = ("execute", 9, (Call("b", "disk"),))
    model = Mock(side_effect=[stale, ready])
    assert solve(3, 2, model) == ready[2]
    assert model.call_args_list == [call(3), call(8)]
    for reply, limit in [(stale, 1), (("reject", 8, ()), 2),
                         (("refresh", 3, ()), 2), (("refresh", 2, ()), 2)]:
        model = Mock(return_value=reply)
        assert solve(3, limit, model) is None
        model.assert_called_once_with(3)
    model = Mock()
    assert solve(3, 0, model) is None
    model.assert_not_called()
