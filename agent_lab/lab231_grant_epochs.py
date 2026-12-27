"""LAB-231 这项诊断权限从哪一轮开始连续有效？

catalog 是运行时允许的 Option 元组。turns 按轮次排列，从 1 开始，每轮是用户明确
授权的完整集合。未提及的项当轮撤销。用户可能请求目录外的操作，直接忽略它们。
返回当前仍获准的每个 Option 到最近一段连续授权起始轮次的映射。没有对话则返回
空字典。服务和工具必须成对匹配，输入只读。目标复杂度与输入总条目数及轮数成正比。

提示：类比 Java Map 的复合键。重复确认同一项和撤销后重新授权会产生不同的起点。
复盘：仅保存最后一轮的集合，能区分这两种对话吗？
"""

from .clarify import OPTIONS, Option
from .scope_history import FULL, LIMITED, LOG, STATUS, WORKER, Turns

HOOK = "grant_epochs"


def solve(catalog: tuple[Option, ...], turns: Turns) -> dict[Option, int]:
    raise NotImplementedError("TODO LAB-231")


def check():
    assert solve(OPTIONS, ()) == {}
    assert solve(OPTIONS, (FULL, FULL)) == {STATUS: 1, LOG: 1}
    assert solve(OPTIONS, (FULL, LIMITED, FULL)) == {STATUS: 1, LOG: 3}
    assert solve(OPTIONS, (FULL, frozenset())) == {}
    assert solve(OPTIONS, (FULL, frozenset(), FULL)) == {STATUS: 3, LOG: 3}
    both = frozenset((LOG, WORKER))
    assert solve(OPTIONS, (both, frozenset((WORKER,)), both)) == {WORKER: 1, LOG: 3}
    assert solve((LOG,), (both,)) == {LOG: 1}
    assert solve((), (FULL,)) == {}
