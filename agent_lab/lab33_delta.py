"""LAB-33 · 恢复后哪些观察需要写回？

saved 是本工单已经校验过的连续日志，从 1 开始。history 是运行时恢复后的完整
成功观察序列，含历史前缀。若 history 变短或与已保存的任一对应位置不同，抛 ValueError。
否则按执行顺序将新增后缀构造成 Entry 元组，使用 task 和延续的序号。
相同工具、相同值在不同位置都可能是合法观察。saved 为空时从 1 开始。
提示　类比只追加日志。先验证历史前缀，再决定应该投递哪些事件。
复盘　读取前缀后另一个进程可能已经写入，为什么还要复用 LAB-29 和 LAB-30？
"""

from .journal import Entry
from .runtime import Event

HOOK = "delta"


def solve(task: str, saved: tuple[Entry, ...], history: tuple[Event, ...]) -> tuple[Entry, ...]:
    raise NotImplementedError("TODO LAB-33")


def check():
    a, b = Event("status", "stopped"), Event("logs", "no space")
    saved = (Entry("T", 1, a), Entry("T", 2, b))
    assert solve("T", (), ()) == (), "空历史"
    assert solve("T", (), (a, b)) == saved, "首次保存"
    assert solve("T", saved, (a, b)) == (), "已全部保存"
    assert solve("T", saved, (a, b, b, a)) == (Entry("T", 3, b), Entry("T", 4, a)), "保留重复"
    assert solve("U", (), (b,)) == (Entry("U", 1, b),), "使用工单参数"
    for history in ((a,), (b, a), (a, Event("logs", "ok"), b), (Event("other", a.value), b)):
        try:
            solve("T", saved, history)
        except ValueError:
            continue
        raise AssertionError("历史分叉需要停止写回")
