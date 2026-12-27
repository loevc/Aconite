"""LAB-210 一次唤醒收到多条回调，哪些需要处理？

queue 是未排序的定时器快照，动作仅有 review 和 sample。只取到期时间 <= now，
且卷存在、代次恰好等于 generations 中当前值的记录。旧代次和未来代次都忽略。
同卷只返回一条。到期的 sample 能替代 review，即使它更晚到期也优先，
同动作选最早到期的记录。最终按所选记录的到期时间、卷名升序返回 Timer 元组。
不得改动输入。未来的 sample 不能阻止已到期的 review。

提示：类比 Go 定时器重置后队列中仍可能留有旧消息，考虑过滤和分组的顺序。
复盘：为什么用队列里最大的代次替代控制器登记值会出错？
"""

from .disk_alarm import Wake
from .patrol import A, B, FRESH, GENERATIONS, QUEUE, Timer

HOOK = "due_timers"


def solve(queue: tuple[Timer, ...], generations: dict[str, int], now: int) -> tuple[Timer, ...]:
    raise NotImplementedError("TODO LAB-210")


def check():
    assert solve(QUEUE, GENERATIONS, 12) == ()
    assert solve(QUEUE, GENERATIONS, 14) == (B, A)
    assert solve(QUEUE[::-1], GENERATIONS, 15) == (B, FRESH)
    early = Timer("a", 4, Wake(13, "sample"))
    assert solve((B, FRESH, early, early), GENERATIONS, 20) == (early, B)
    assert solve((Timer("a", 5, Wake(1, "sample")), A), GENERATIONS, 20) == (A,)
    assert solve(QUEUE, {}, 100) == ()
    assert solve((), GENERATIONS, 100) == ()
