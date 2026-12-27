"""LAB-88 · 在看到现场结果之前，为所有可能故障选择一套固定检查。

每个原因对每种工具恰有一个预测。选择 prices 中的一组工具，使任意两个不同
原因至少在一个所选工具上预测值不同。总成本不超过 budget，优先最小总成本，
再选工具数量最少者，仍平局选原始下标元组字典序最小者。返回按输入顺序排列的
工具名元组。原因不足两个返回空元组；无可行方案返回 None。
工具名唯一，正整数成本，预算非负，最多 10 种工具。不能读取实际工具样本。
提示　类比给 Java 联合索引选列，检查候选列能否区分每行。可看 itertools.combinations。
复盘　工具升至数百种时，穷举的开销会如何变化？固定检查和逐步决策各有什么代价？
"""

from .diagnosis import Cause
from .runtime import Event

HOOK = "panel"


def solve(options: tuple[Cause, ...], prices: tuple[tuple[str, int], ...],
          budget: int) -> tuple[str, ...] | None:
    raise NotImplementedError("TODO LAB-88")


def check():
    rows = tuple(Cause(str(i), (Event("x", str(i // 2)), Event("y", str(i % 2)),
                                Event("z", str(i)), Event("a", str(i)))) for i in range(4))
    cheap = (("y", 1), ("z", 3), ("x", 1))
    assert solve(rows, cheap, 3) == ("y", "x"), "成本优先且保持原序"
    assert solve(rows, cheap, 1) is None
    assert solve(rows, (("x", 1), ("y", 1), ("z", 2)), 2) == ("z",), "同价少调用"
    assert solve(rows, (("z", 2), ("a", 2)), 2) == ("z",), "按下标决胜"
    assert solve(rows, (("x", 1),), 20) is None, "再多预算也无法区分"
    assert solve(rows[:1], (), 0) == ()
    assert solve((), cheap, 0) == ()
