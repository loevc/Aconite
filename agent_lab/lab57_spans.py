"""LAB-57 · 按来源合并重叠摘录，保留可回查的位置。

notes 是本轮已获准的检索结果，ID 唯一，顺序即排名。每个 Span 指向同一份笔记中
Python 字符串的半开区间 [start, end)。要求来源存在、偏移为严格整数、
0 <= start < end <= 原文长度。非法输入抛 ValueError，不能只返回合法部分。
在同一来源内合并重叠或首尾相接的区间，重复、嵌套、连续多次重叠也要处理。
不同来源绝不合并。返回 Span 元组，先按 notes 顺序，再按起点升序。
提示　类比合并同一文件的读取范围。中文样本的字符下标与 UTF-8 字节偏移不同。
复盘　如果检索后文档更新了，只有来源 ID 和偏移量能保证引用仍然准确吗？
"""

from .memory import Note
from .retrieval import Span

HOOK = "spans"


def solve(notes: tuple[Note, ...], spans: tuple[Span, ...]) -> tuple[Span, ...]:
    raise NotImplementedError("TODO LAB-57")


def check():
    notes = (Note("z", "u", "s", "磁盘空间不足"), Note("a", "u", "s", "01234567"))
    assert solve(notes, ()) == (), "空摘录"
    selected = (Span("a", 5, 8), Span("z", 3, 6), Span("a", 0, 3),
                Span("z", 0, 2), Span("z", 1, 3), Span("a", 1, 2), Span("a", 0, 3))
    assert solve(notes, selected) == (Span("z", 0, 6), Span("a", 0, 3), Span("a", 5, 8)), "合并与排序"
    for key, start, end in (("other", 0, 1), ("z", 0, 7), ("a", -1, 2), ("a", 4, 4),
                            ("z", 3, 1), ("z", False, 1), ("a", 0, 2.0)):
        try:
            solve(notes, (selected[0], Span(key, start, end)))
        except ValueError:
            continue
        raise AssertionError((key, start, end))
