"""LAB-286 多份报告都读过，用户说“继续”时该接哪一份？

turn 是当前轮次。history 是当前会话内已授权的阅读事件，顺序不定，可能重复。
每轮最多读一份报告，bookmark 为 None 表示读完。named 为明确指定的交付编号，
未点名则为 None。先校验全部历史：轮次必须是早于当前轮的正整数（排除 bool），
同一轮不同事件或书签与事件交付编号不符均抛 ValueError。完全相同的重复可接受。

点名时取该报告最近一次阅读事件，没有则返回 missing，不能借用其他报告的书签。
未点名时只沿用紧邻上一轮的阅读事件。上一轮没有阅读记录时，有历史返回 ask，
无历史返回 missing。选中已读完的事件返回 end，不要退回更早的未读书签。
选中未读完事件则返回其 Bookmark。输入其余字段合法，不得修改输入。

提示：类似 Go 服务用事件日志恢复会话状态，先区分“读完了”和“没有记录”。
复盘：为什么按书签的存储顺序取最后一条，可能在用户换话题后读错报告？
"""

from dataclasses import replace

from .page_inbox import Bookmark, ReadingFocus

HOOK = "choose_bookmark"


def solve(turn: int, named: str | None, history: tuple[ReadingFocus, ...]) -> Bookmark | str:
    raise NotImplementedError("TODO LAB-286")


def check():
    a = ReadingFocus("a", 1, Bookmark("a", 9, 3, 2))
    b = ReadingFocus("b", 2, Bookmark("b", 4, 2, 2))
    later = ReadingFocus("a", 3, Bookmark("a", 9, 3, 3))
    done = ReadingFocus("a", 4, None)
    assert solve(3, None, (b, a, b)) == b.bookmark
    assert solve(4, "a", (later, b, a)) == later.bookmark
    assert solve(5, None, (done, a, b)) == "end"
    assert solve(7, "a", (done, later)) == "end"
    assert solve(7, "b", (done, b)) == b.bookmark
    assert solve(3, "absent", (b, a)) == "missing"
    assert solve(7, None, (b,)) == "ask"
    assert solve(1, None, ()) == "missing"
    for invalid in (replace(b, turn=1), replace(b, turn=0), replace(a, turn=True), replace(b, turn=2.5),
                    replace(b, turn=5), replace(b, turn=6), replace(b, delivery="other")):
        try:
            solve(5, "a", (a, done, invalid))
        except ValueError:
            continue
        raise AssertionError("点名也不能跳过历史一致性检查")
