"""LAB-05 · 给决策器一份有限的观察快照。

从 history 中取最后 size 个事件，保持原始顺序和重复项，返回元组。容量超过长度时全取。
零容量返回空元组。负数抛 ValueError。完整记录仍用于 LAB-04 引用。
提示　对照 Go 切片，单独推演 Python 中负零下标的含义。
复盘　按条数限制视图，能保证模型输入不超过 token 上限吗？
"""

from .runtime import Event

HOOK = "window"


def solve(history: tuple[Event, ...], size: int) -> tuple[Event, ...]:
    raise NotImplementedError("TODO LAB-05")


def check():
    a = Event("logs", "a")
    b = Event("disk", "b")
    history = (a, b, b)
    assert solve(history, 2) == (b, b), "保留重复"
    assert solve((a, b), 2) == (a, b), "顺序"
    assert solve(history, 0) == (), "零容量"
    assert solve(history, 8) == history, "容量充足"
    assert solve((), 1) == (), "空历史"
    try:
        solve(history, -1)
    except ValueError:
        return
    raise AssertionError("负容量应拒绝")
