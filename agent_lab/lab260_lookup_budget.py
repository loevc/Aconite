"""LAB-260 检索到提交之间用户改口了，如何跨重试共享页数预算？

budget 是总页数上限，必须为非负 int，排除 bool。非法时先抛 ValueError。
有余额时向 prepare 传入全部剩余页数，得到 (Selection, 实际浏览页数)。每次都从
第一页重新检索。实际页数必须为正 int，排除 bool，且不超过本次余额，否则在
提交前抛 ValueError。按实际页数扣费，即使本次提交失败也不退回。
把 Selection 原样交给 commit 一次，包括空选择和正好用完预算的情况。
成功立即返回 True。仅当返回 False（用户版本已变）且仍有余额时重试。
没有预算可继续时返回 False。回调异常直接传播，不能复用或合并旧选择。

提示：类比 Go 请求级预算，分页器和重试循环分别拥有哪些计数器？
复盘：SQLite 能保证一轮读取一致，为什么仍可能要从第一页重新检索？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .memory_forget import Selection

HOOK = "lookup_budget"


def solve(budget: int, prepare: Callable[[int], tuple[Selection, int]],
          commit: Callable[[Selection], bool]) -> bool:
    raise NotImplementedError("TODO LAB-260")


def check():
    old, fresh, empty = Selection(0, ("summary-v1",)), Selection(1, ("lang",)), Selection(2, ())
    ops = Mock()
    ops.prepare.side_effect = [(old, 1), (fresh, 3)]
    ops.commit.side_effect = [False, True]
    assert solve(4, ops.prepare, ops.commit) is True
    assert ops.mock_calls == [call.prepare(4), call.commit(old), call.prepare(3), call.commit(fresh)]
    ops.reset_mock()
    ops.prepare.side_effect = [(empty, 1)]
    ops.commit.side_effect = [True]
    assert solve(5, ops.prepare, ops.commit) is True
    assert ops.mock_calls == [call.prepare(5), call.commit(empty)]
    assert solve(1, Mock(side_effect=[(old, 1)]), Mock(side_effect=[False])) is False
    ops.reset_mock()
    assert solve(0, ops.prepare, ops.commit) is False and not ops.mock_calls
    for bad in (True, -1, 1.0):
        try:
            solve(bad, ops.prepare, ops.commit)
        except ValueError:
            assert not ops.mock_calls
            continue
        raise AssertionError("预算类型或范围错误")
    for cost in (True, 0, -1, 1.5, 3):
        write = Mock()
        try:
            solve(2, Mock(side_effect=[(old, cost)]), write)
        except ValueError:
            write.assert_not_called()
            continue
        raise AssertionError("异常页数不应进入提交阶段")
    failure = RuntimeError("snapshot unavailable")
    read = Mock(side_effect=[failure])
    try:
        solve(2, read, ops.commit)
    except RuntimeError as exc:
        assert exc is failure and read.call_count == 1
        ops.commit.assert_not_called()
        return
    raise AssertionError("快照错误不能视为用户版本变化")
