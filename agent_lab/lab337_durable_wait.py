"""LAB-337 生成者提交后直接退出，如何补上没有发出的进程内通知？

seen 是 LAB-336 在查询前取得的持久序号。local() 是进程内广播序号，
durable() 每次用新连接读取当前读者的持久序号。两个计数器独立，不能相互比较。
所有序号均须为非负整数（排除 bool），持久序号不能小于 seen，非法时立即抛 ValueError。

先校验 seen。随后记录一次本地序号，再读一次持久序号。若持久序号已前进，
直接返回 True。否则调用一次 pause(记录的本地序号)，由它执行有时限的等待。
不论它返回 True 还是 False，均须重新读取一次持久序号。只有持久序号前进才返回
True，未变返回 False。任何回调异常原样传播，不自行重试或读取回答。

提示：类比 Go 中的唤醒信号和数据库事务。画出“先读库再订阅”可能丢失通知的窗口。
复盘：为什么读取时要开启新的快照？收到变化后为什么仍要核对 LAB-331 的授权？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

HOOK = "durable_wait"


def solve(seen: int, local: Callable[[], int], durable: Callable[[], int],
          pause: Callable[[int], bool]) -> bool:
    raise NotImplementedError("TODO LAB-337")


def check():
    for reads, hint, result in (([11], False, True), ([8, 8], True, False),
                                ([8, 12], False, True), ([8, 8], False, False), ([8, 9], True, True)):
        ops = Mock()
        ops.local.return_value = 43
        ops.durable.side_effect = reads
        ops.pause.return_value = hint
        assert solve(8, ops.local, ops.durable, ops.pause) is result
        expected = [call.local(), call.durable()]
        if len(reads) == 2:
            expected.extend([call.pause(43), call.durable()])
        assert ops.mock_calls == expected
    for seen, local, reads, count in ((True, 0, [], 0), (-1, 0, [], 0), (1.5, 0, [], 0),
                                      (0, False, [], 1), (0, -1, [], 1), (2, 0, [1], 2),
                                      (0, 2, [True], 2), (3, 0, [3, 2], 4), (0, 2, [0, 1.0], 4)):
        ops = Mock()
        ops.local.return_value = local
        ops.durable.side_effect = reads
        ops.pause.return_value = False
        try:
            solve(seen, ops.local, ops.durable, ops.pause)
        except ValueError:
            assert len(ops.mock_calls) == count
        else:
            raise AssertionError("不能接受非法或倒退的序号")
    error = OSError("重连失败")
    try:
        solve(0, lambda: 0, Mock(side_effect=[0, error]), lambda _: True)
    except OSError as exc:
        assert exc is error
    else:
        raise AssertionError("不能把读取失败当作等待超时")
