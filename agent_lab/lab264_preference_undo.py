"""LAB-264 用户要求撤销一次会话编辑，如何保护后来的修改？

before、applied、current 是同一用户同一会话编辑前、刚编辑后和现在的原始设置。
键缺失表示继承，None 表示显式使用默认值，字符串表示指定值。输入值均合法。
仅考虑 slots 内字段。原编辑未改变的字段、已经回到原状态的字段均跳过。
仍处于刚编辑后状态的字段可恢复，按原状态生成 inherit、reset 或 set 操作。
其余字段发生冲突。任一冲突都要放弃整批操作，列出全部冲突字段。
两类输出均遵循 slots 顺序，重复目标抛 ValueError。不得修改输入。

提示：想想 Go 的 value, ok := m[key] 为什么需要第二个返回值。
复盘：用户改成表格又改回默认，这三份快照能识别中间的修改吗？
"""

from .preferences import Edit, Undo

HOOK = "preference_undo"
Snapshot = dict[str, str | None]


def solve(slots: tuple[str, ...], before: Snapshot, applied: Snapshot, current: Snapshot) -> Undo:
    raise NotImplementedError("TODO LAB-264")


def check():
    slots = ("style", "language")
    before = {"language": None}
    applied = {"language": "中文", "style": None}
    current = applied.copy()
    copies = tuple(d.copy() for d in (before, applied, current))
    assert solve(slots, before, applied, current) == Undo((Edit("style", "inherit"), Edit("language", "reset")), ())
    assert (before, applied, current) == copies
    assert solve(slots, before, applied, before) == Undo((), ())
    assert solve(slots, before, applied, {"language": "中文", "style": "列表"}) == Undo((), ("style",))
    assert solve(slots, before, applied, {"language": "英文", "style": "列表"}) == Undo((), slots)
    assert solve(slots, {"style": "列表"}, {"style": None}, applied) == Undo((Edit("style", "set", "列表"),), ())
    assert solve(("language",), before, applied, {"language": None, "style": "表格"}) == Undo((), ())
    assert solve((), before, applied, current) == Undo((), ())
    try:
        solve(("style", "style"), {}, {}, {})
    except ValueError:
        return
    raise AssertionError("需要拒绝重复目标")
