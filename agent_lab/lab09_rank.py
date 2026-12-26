"""LAB-09 · 用最简单的词项检索建立可解释的基线。

输入已隔离的候选笔记，返回最多 k 个 ID 的元组。文本和查询都用 casefold 后按空白
切词。得分为共同的不同词数。忽略零分，降序排列，平分时保留输入顺序。
k 是非负整数。负整数抛 ValueError。此处不做中文分词或标点处理。
提示　先手算每篇笔记的词集合，再考虑稳定排序。
复盘　若用户查询 storage full，而原文只有 disk quota，这种方法会怎样？
"""

from .memory import Note

HOOK = "rank"


def solve(notes: tuple[Note, ...], query: str, k: int) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-09")


def check():
    notes = (
        Note("z", "u", "s", "Disk disk DISK"),
        Note("a", "u", "s", "LOGS"),
        Note("c", "u", "s", "logs\tdisk"),
        Note("b", "u", "s", "diskette"),
    )
    assert solve(notes, "disk logs disk", 8) == ("c", "z", "a"), "去重与平分"
    assert solve(notes, "  LOGS\ndisk", 2) == ("c", "z"), "先排序再截断"
    assert solve(notes, "disk", 0) == (), "零配额"
    assert solve(notes, "   ", 2) == (), "空查询"
    assert solve(notes, "cpu", 1) == (), "无匹配"
    assert solve((), "disk", 2) == (), "无候选"
    try:
        solve(notes, "disk", -1)
    except ValueError:
        return
    raise AssertionError("负数不能充当切片上界")
