"""LAB-480 轮询刚决定休眠，消息就到了，怎样避免丢失唤醒？

signal 是 context_checkpoint.ReceiptSignal。生产者在条件变量 changed
的锁内递增 version 或设置 closed，然后广播。seen 是上次轮询看到的
版本。deadline 是单调时钟的绝对截止时刻，now() 与它使用相同单位（秒）。

持有 changed 的锁检查状态，按以下优先级返回 (状态, 当前版本)。
1. version > seen 返回 changed，即使同时关闭，也先让调用方处理余下消息。
2. closed 为真返回 closed，表示没有更新且以后不会再来消息。
3. 已到截止时刻返回 timeout。否则用 changed.wait(剩余秒数) 等待，
   每次返回后重新检查全部条件。广播可能没有新消息，等待超时重新
   获得锁时也可能已有新版本。不要根据 wait 的布尔结果直接下结论。

不改写信号，不自行 sleep，不创建线程。异常原样传播，确保释放锁。
单题验收用脚本模拟等待，无需完成 LAB-479。
提示　类比 Java Condition.await。考虑检查状态和进入等待之间若先
释放锁会发生什么。复盘　多个消费者醒来后，为什么仍要重新读取队列？
"""

from collections.abc import Callable
from unittest.mock import patch

from .context_checkpoint import ReceiptSignal

HOOK = "await_receipt_signal"


def solve(signal: ReceiptSignal, seen: int, deadline: float,
          now: Callable[[], float]) -> tuple[str, int]:
    raise NotImplementedError("TODO LAB-480")


def check():
    signal = ReceiptSignal()
    signal.publish()
    signal.close()
    with patch.object(signal.changed, "wait", side_effect=AssertionError("无需等待")):
        assert solve(signal, 0, 0, lambda: 0) == ("changed", 1)
        assert solve(signal, 1, 0, lambda: 0) == ("closed", 1)

    def run(script, expected):
        signal = ReceiptSignal()
        clock = [2.0]
        events = iter(script)

        def wait(timeout=None):
            signal.changed.notify(0)  # 没有持有锁时会抛出 RuntimeError
            assert timeout == 10 - clock[0] and timeout > 0
            event = next(events, None)
            assert event is not None, "等待次数超出预期"
            clock[0], signal.version, signal.closed, notified = event
            return notified

        with patch.object(signal.changed, "wait", wait):
            assert solve(signal, 0, 10, lambda: clock[0]) == expected
        assert next(events, None) is None

    run([(4, 0, False, True), (7, 0, False, True), (10, 0, False, False)], ("timeout", 0))
    run([(4, 0, False, True), (10, 3, True, False)], ("changed", 3))
    run([(6, 0, True, True)], ("closed", 0))
    run([(5, 2, False, True)], ("changed", 2))
    signal = ReceiptSignal()
    failure = OSError("等待中断")
    with patch.object(signal.changed, "wait", side_effect=failure):
        try:
            solve(signal, 0, 10, lambda: 2)
        except OSError as exc:
            assert exc is failure
        else:
            raise AssertionError("等待异常必须传播")
    try:
        signal.changed.notify(0)
    except RuntimeError:
        return
    raise AssertionError("异常后仍持有条件变量的锁")
