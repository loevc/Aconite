"""LAB-263 用户修改偏好后，Agent 如何解释本轮和下轮分别受到的影响？

slots 是本次编辑的字段，按指令顺序排列。四份视图由 261 解析，依次为本轮未编辑、
本轮已编辑、下轮未编辑、下轮已编辑。预测下轮时假设不再收到新的指令。
每个字段只在同一轮内比较编辑前后。值不同记 value（即使来源也变了），值相同
但来源不同记 origin，两者均相同记 same。保留没有变化的编辑项，忽略其余字段。
按 slots 顺序返回 Impact 元组。重复字段或目标字段在任一视图中缺失均抛 ValueError，
不得修改输入。空编辑返回空元组。

提示：类似 Java 后端的配置预览，把轮次与是否应用修改分成两条独立的比较维度。
复盘：如果只把本轮当前值和下一轮新值比较，哪些自然失效的设置会被误报为编辑效果？
"""

from .preferences import Choice, Impact

HOOK = "preference_impact"
View = dict[str, Choice]


def solve(slots: tuple[str, ...], before: View, after: View,
          next_before: View, next_after: View) -> tuple[Impact, ...]:
    raise NotImplementedError("TODO LAB-263")


def check():
    now = {"style": Choice("短段落", "turn"), "language": Choice("中文", "turn")}
    later = {"style": Choice("列表", "session"), "language": Choice("英文", "memory")}
    revised = {"style": Choice("表格", "memory"), "language": Choice("英文", "session")}
    assert solve(("language", "style"), now, now, later, revised) == (
        Impact("language", "same", "origin"), Impact("style", "same", "value"))
    assert solve(("style",), now, now, later, later) == (Impact("style", "same", "same"),)
    assert solve(("style",), later, revised, now, now) == (Impact("style", "value", "same"),)
    assert solve(("language",), later, revised, later, revised) == (Impact("language", "origin", "origin"),)
    assert solve((), {}, {}, {}, {}) == ()
    views = (now, now, later, revised)
    for index in range(5):
        slots = ("style", "style") if index == 4 else ("style",)
        copies = [dict(view) for view in views]
        if index < 4:
            del copies[index]["style"]
        try:
            solve(slots, *copies)
        except ValueError:
            continue
        raise AssertionError("缺失或重复的编辑字段必须拒绝")
