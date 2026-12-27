"""LAB-142 · 分开记录缓存不一致与用户读到错误结果。

frames 是每个原子步骤完成后的快照。返回二元组，分别是 cached 和 served
首次出现非空且不等于该步 epoch 的步骤编号。编号从 1 开始，未出现用 None。
两个位置独立计算，后续清空或修复都不能抹掉历史。以快照为准，无需推断
是哪种操作造成变化。0 是合法版本。大于当前版本也视为异常。
提示　类比 Java 的 Integer 可空字段，注意版本零与未命中之间的区别。
复盘　只监控用户读到的结果，为什么可能错过缓存污染？
"""

from .interleaving import Frame

HOOK = "stale_steps"


def solve(frames: tuple[Frame, ...]) -> tuple[int | None, int | None]:
    raise NotImplementedError("TODO LAB-142")


def check():
    ok = Frame("lookup", 0, 0, 0)
    bad = Frame("write", 1, 0, None)
    hit = Frame("lookup", 1, 0, 0)
    clear = Frame("invalidate", 2, None, None)
    assert solve(()) == (None, None)
    assert solve((ok, clear)) == (None, None)
    assert solve((ok, bad, hit, hit, clear)) == (2, 3)
    assert solve((bad, clear)) == (1, None)
    assert solve((hit,)) == (1, 1)
    assert solve((Frame("lookup", 2, 2, 3),)) == (None, 1)
