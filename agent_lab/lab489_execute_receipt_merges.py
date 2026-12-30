"""LAB-489 归并输出能放进临时盘，为什么执行到一半仍可能空间不足？

weights 和 steps 是 LAB-488 格式的原始大小与合法计划。原始编号从 0
开始，第 i 步输出编号是 len(weights) + i。原件在只读归档中，不占
临时额度，不得删除。初始临时占用为 0，capacity 是非负整数。

按顺序执行。调用 write(输出编号, 输入编号元组, 预留大小) 前，按各
输入当前实际大小之和预留空间。写入期间所有在用临时块仍占空间。
若合计超过 capacity，不调用 write，清理所有在用临时块并返回 None。
write 成功时返回去重后的实际大小，保证在 0 和预留大小之间（含端点）。
此时才按输入顺序调用 discard(编号) 回收本步消费的临时块。

write 抛异常时自身会清理未完成的输出。调用方应按编号降序清理所有
仍在用的临时块，再原样传播异常。额度不足也用这个清理顺序。
discard 不抛异常。成功返回 (最终编号, 实际大小, 历次预留期间的峰值占用)，
最终输出交给调用者，不回收。单个原件返回 (0, 原大小, 0)，空输入
返回 (None, 0, 0)。无需完成 LAB-488。

提示　类比 Go 的临时文件管理。分别画出写入前、写入中、写入后的
存活文件，注意未参与本步的临时块。复盘　若进程被强制终止，
哪些资源无法靠异常处理回收？
"""

from collections.abc import Callable

HOOK = "execute_receipt_merges"
Step = tuple[int, ...]


def solve(weights: tuple[int, ...], steps: tuple[Step, ...], capacity: int,
          write: Callable[[int, Step, int], int], discard: Callable[[int], None]
          ) -> tuple[int | None, int, int] | None:
    raise NotImplementedError("TODO LAB-489")


def check():
    weights = (2, 2, 3, 3, 4)
    steps = ((0, 1), (2, 3), (5, 4), (6, 7))
    events = []
    failure = OSError("归并写入失败")

    def write(key, inputs, reserve):
        events.append((key, inputs, reserve))
        if key == fail_at:
            raise failure
        return {5: 3, 6: 4, 7: 5, 8: 7}[key]

    def discard(key):
        events.append(("drop", key))

    fail_at = None
    assert solve((), (), 0, write, discard) == (None, 0, 0)
    assert solve((8,), (), 0, write, discard) == (0, 8, 0)
    assert solve(weights, steps, 3, write, discard) is None
    assert not events
    prefix = [(5, (0, 1), 4), (6, (2, 3), 6), (7, (5, 4), 7), ("drop", 5)]
    assert solve(weights, steps, 18, write, discard) == (8, 7, 18)
    assert events == prefix + [(8, (6, 7), 9), ("drop", 6), ("drop", 7)]
    events.clear()
    assert solve(weights, steps, 17, write, discard) is None
    assert events == prefix + [("drop", 7), ("drop", 6)]
    events.clear()
    assert solve(weights, steps, 13, write, discard) is None
    assert events == prefix[:2] + [("drop", 6), ("drop", 5)]
    events.clear()
    fail_at = 8
    try:
        solve(weights, steps, 18, write, discard)
    except OSError as exc:
        assert exc is failure
    else:
        raise AssertionError("写入失败应传播")
    assert events == prefix + [(8, (6, 7), 9), ("drop", 7), ("drop", 6)]
    assert solve((0, 0), ((0, 1),), 0, lambda *_: 0, discard) == (2, 0, 0)
