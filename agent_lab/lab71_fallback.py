"""LAB-71 · 主工具不可用时，保留还能取得的证据。

preferred 是有序的候选工具名，可重复。只能选 allowed 中已授权、未被 blocked
熔断或保留给探测、且尚未出现在 used 中的工具。返回第一个合格名称；
没有候选则返回 None，禁止从候选之外补选。运行时会在每次成功后更新 used。
提示　类比 Java 服务降级时先筛掉不可用实例，再考虑业务优先级。
复盘　磁盘已满能否证明日志中出现过 no space？报告应该如何标记未验证项？
"""

HOOK = "fallback"


def solve(preferred: tuple[str, ...], allowed: frozenset[str], blocked: frozenset[str],
          used: frozenset[str]) -> str | None:
    raise NotImplementedError("TODO LAB-71")


def check():
    order = ("y", "z", "z", "a", "b")
    allowed = frozenset({"a", "b", "z", "other"})
    empty = frozenset()
    assert solve(order, allowed, empty, empty) == "z", "保持业务优先级"
    assert solve(order, allowed, frozenset({"z"}), empty) == "a"
    assert solve(order, allowed, frozenset({"a"}), frozenset({"z"})) == "b"
    assert solve(order, allowed, frozenset({"a", "b"}), frozenset({"z"})) is None
    assert solve((), allowed, empty, empty) is None
    assert solve(order, empty, empty, empty) is None
