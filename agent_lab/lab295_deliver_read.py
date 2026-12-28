"""LAB-295 接收方保存了正文，但确认丢失。重启后能安全地再投一次吗？

每次只尝试一条合法待办一次。key 是 (菜单编号, 消息编号)，mark 是当时保存的书签。
调用 read(mark) 一次，缺页返回 missing，不发消息。否则调用 send(key, mark, 正文)
一次，保持任务身份与正文原样。仅当 send 抛 TimeoutError 时返回 retry，不在本轮重发。
返回 conflict 表示同键不同内容，此时返回 conflict。未知回执抛 ValueError。

仅 accepted（新收录）和 duplicate（已收录且内容相同）允许调用一次 finish(key, mark)。
它原子删除仍符合快照的待办，成功返回 True，否则返回 False。分别将结果映射到
done 和 stale。除上面明确处理的发送超时外，所有异常原样传播。

提示：类比 Go 工作队列，把读取、外部调用、确认拆开。只有接收方知道是否已经收录。
复盘：为什么只用报告编号做幂等键，会让另一次合法的续读请求也被去重？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .page_inbox import Bookmark, Reading

HOOK = "deliver_read"
Key = tuple[str, str]


def solve(key: Key, mark: Bookmark, read: Callable[[Bookmark], Reading | None],
          send: Callable[[Key, Bookmark, str], str], finish: Callable[[Key, Bookmark], bool]) -> str:
    raise NotImplementedError("TODO LAB-295")


def check():
    key = ("m:7", "b")
    mark = Bookmark("d9", 3, 4, 2)
    page = Reading(3, 2, " 观察\n", Bookmark("d9", 3, 4, 3))
    for receipt, removed, expected in (("accepted", True, "done"), ("duplicate", True, "done"),
                                       ("accepted", False, "stale"), ("duplicate", False, "stale"),
                                       ("conflict", False, "conflict"), (TimeoutError(), False, "retry")):
        ops = Mock()
        ops.read.return_value = page
        ops.send.side_effect = [receipt]
        ops.finish.return_value = removed
        assert solve(key, mark, ops.read, ops.send, ops.finish) == expected
        calls = [call.read(mark), call.send(key, mark, page.body)]
        if expected in ("done", "stale"):
            calls.append(call.finish(key, mark))
        assert ops.mock_calls == calls

    forbidden = Mock(side_effect=AssertionError("不可发送或删除"))
    assert solve(key, mark, Mock(return_value=None), forbidden, forbidden) == "missing"
    try:
        solve(key, mark, Mock(return_value=page), Mock(return_value="ok"), forbidden)
    except ValueError:
        pass
    else:
        raise AssertionError("未知回执不能确认")
    for stage, error in (("read", TimeoutError()), ("send", OSError()), ("finish", TimeoutError())):
        ops = Mock()
        ops.read.return_value = page
        ops.send.return_value = "accepted"
        getattr(ops, stage).side_effect = error
        try:
            solve(key, mark, ops.read, ops.send, ops.finish)
        except OSError as exc:
            assert exc is error
        else:
            raise AssertionError("异常处理范围过宽")
        if stage != "finish":
            ops.finish.assert_not_called()
