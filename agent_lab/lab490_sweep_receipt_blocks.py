"""LAB-490 进程崩溃后，能直接删除上次没用到的归并块吗？

LAB-489 的回收请求可能还在内存队列里，进程就退出了。重启后只扫描
临时区。previous 和 current 是相邻两次完整扫描，每行是
(块编号, 代次, 是否被引用)，顺序任意，单次编号唯一。任务和已发布
结果都能持有引用。同一编号重新写入时一定换代，代次不会复用。

仅对两次都出现、代次相同且两次都无人引用的块，按编号升序各调用
一次 remove_if_idle(编号, 代次)。存储层会原子核对代次和当前引用，
成功删除返回 True。若扫描后被抢占、替换或已消失，返回 False，
跳过并继续，不重试。返回实际删除的 (编号, 代次) 元组序列。
无需完成 LAB-489，也无需实现存储层。

提示　类比 Java 的带版本号条件更新。先想清楚哪些行有资格发请求，
再想想受影响行数为零意味着什么。
复盘　即使连续两次扫描都没看到引用，为什么仍需要原子检查？
"""

from collections.abc import Callable

HOOK = "sweep_receipt_blocks"
Scan = tuple[tuple[int, int, bool], ...]


def solve(previous: Scan, current: Scan, remove_if_idle: Callable[[int, int], bool]
          ) -> tuple[tuple[int, int], ...]:
    raise NotImplementedError("TODO LAB-490")


def check():
    calls = []

    def remove(key, generation):
        calls.append((key, generation))
        return key != 3

    old = ((9, 4, False), (2, 1, True), (3, 7, False), (1, 2, False),
           (5, 9, False), (6, 8, False), (7, 1, False))
    new = ((9, 4, False), (7, 2, False), (2, 1, False), (3, 7, False),
           (5, 9, True), (8, 1, False), (1, 2, False))
    assert solve((), new, remove) == ()
    assert solve(old, (), remove) == ()
    assert not calls
    assert solve(old, new, remove) == ((1, 2), (9, 4))
    assert calls == [(1, 2), (3, 7), (9, 4)]
    calls.clear()
    assert solve(new, new, remove) == ((1, 2), (2, 1), (7, 2), (8, 1), (9, 4))
    assert calls == [(1, 2), (2, 1), (3, 7), (7, 2), (8, 1), (9, 4)]
