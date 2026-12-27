"""LAB-253 检索后、拼入模型上下文前，用户又要求遗忘。

prepare() 根据当时的用户版本选出 Selection，只含版本号和编号。每次检索后立即把
结果原样交给 commit(selection)，包括空选择。存储原子检查版本并按权限读取正文。
返回 True 表示已提交，立即返回 True。False 表示版本已变，未写入任何内容。
仅在版本变化时允许重新 prepare，最多重试 retries 次。耗尽返回 False，本次不用记忆。
任何回调异常原样抛出。retries 必须为非负 int，排除 bool，非法先抛 ValueError。
不得缓存旧选择、改写版本号或自行取正文。

提示：类比 Java 乐观锁，重试应覆盖哪些依赖旧快照的计算？
复盘：成功提交空选择与重试耗尽都没有附加偏好，为什么要区分这两个状态？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .memory_forget import Selection

HOOK = "attach_memory"


def solve(retries: int, prepare: Callable[[], Selection], commit: Callable[[Selection], bool]) -> bool:
    raise NotImplementedError("TODO LAB-253")


def check():
    old, new = Selection(4, ("summary",)), Selection(9, ("lang",))
    ops = Mock()
    ops.prepare.side_effect = [old, new]
    ops.commit.side_effect = [False, True]
    assert solve(3, ops.prepare, ops.commit) is True
    assert ops.mock_calls == [call.prepare(), call.commit(old), call.prepare(), call.commit(new)]
    for retries in (0, 2):
        read = Mock(return_value=old)
        write = Mock(return_value=False)
        assert solve(retries, read, write) is False
        assert read.call_count == write.call_count == retries + 1
    empty = Selection(3, ())
    write = Mock(return_value=True)
    assert solve(0, Mock(return_value=empty), write) is True
    write.assert_called_once_with(empty)
    for bad in (-1, True, 0.5):
        read = Mock()
        try:
            solve(bad, read, Mock())
        except ValueError:
            read.assert_not_called()
            continue
        raise AssertionError("重试次数无效")
    error = PermissionError("revoked")
    read = Mock(return_value=old)
    try:
        solve(2, read, Mock(side_effect=error))
    except PermissionError as exc:
        assert exc is error and read.call_count == 1
        return
    raise AssertionError("权限异常不能当作版本冲突")
