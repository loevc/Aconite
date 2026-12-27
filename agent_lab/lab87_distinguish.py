"""LAB-87 · 选择一次最值得做的检查。

options 是仍成立的原因。prices 按优先顺序列出未检查工具与正整数成本，
工具名唯一，每种原因对每种候选工具恰有一个预测。budget 是剩余点数。
一项检查若对两个原因预测出不同值，就能区分这一对原因。每个无序对只计一次。
在可负担的工具中，选择“可区分的原因对数 / 成本”最大的工具名。
用精确比值，平局取输入靠前者。没有正收益、无可用工具或不足两个原因返回 None。
提示　类比 Go 的表驱动测试，先手画三种故障对应的三对组合。可用 Fraction。
复盘　一步收益最高的选择，能否保证整个诊断所需总成本最低？
"""

from .diagnosis import Cause
from .runtime import Event

HOOK = "distinguish"


def solve(options: tuple[Cause, ...], prices: tuple[tuple[str, int], ...],
          budget: int) -> str | None:
    raise NotImplementedError("TODO LAB-87")


def check():
    rows = tuple(Cause(str(i), (Event("x", str(i)), Event("y", str(i % 2)), Event("z", "ok")))
                 for i in range(4))
    assert solve(rows, (("x", 4), ("y", 2)), 4) == "y", "不能只数不同取值"
    assert solve(rows, (("x", 3), ("y", 2)), 3) == "x", "同分按顺序"
    assert solve(rows, (("y", 2), ("x", 3)), 3) == "y"
    assert solve(rows, (("x", 4), ("y", 3)), 3) == "y", "高收益工具超预算"
    assert solve(rows, (("z", 1), ("x", 5)), 4) is None
    assert solve(rows[:1], (("x", 1),), 1) is None
    assert solve(rows, (), 0) is None
    n = 10**18
    assert solve(rows, (("x", 3 * n + 1), ("y", 2 * n)), 4 * n) == "y", "精确比较"
