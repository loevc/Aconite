"""LAB-288 用户选“第 2 个”，但候选列表刚刚重排，如何解析？

menu 是本会话仍在等待回复的菜单快照，shown 按实际展示顺序保存原始书签。
reply_id 指向用户作答的菜单，index 是结构化选项编号，从 1 开始。
current 是运行时重新核验后仍可读的最新书签，顺序可能变化。两份列表各自
每个交付至多一项。依次处理以下情况：

1. 菜单编号不匹配返回 ignore，不能把旧回复套到新问题上。
2. 选项编号非整数、为 bool 或超出原菜单范围，返回 invalid。
3. 原选项已经不可读，或对应书签任一字段变化，返回 refresh。
4. 其余情况返回原选项的 Bookmark。其他选项变化不影响此次选择。

提示：像 Java 表单回调一样，先还原提交时的选项含义，再检查当前权限与阅读位置。
复盘：只比较交付编号，可能把用户带到哪一个不同的版本或页码？
"""

from dataclasses import replace

from .page_inbox import Bookmark, ReadingMenu

HOOK = "resolve_menu_pick"


def solve(menu: ReadingMenu, reply_id: str, index: int, current: tuple[Bookmark, ...]) -> Bookmark | str:
    raise NotImplementedError("TODO LAB-288")


def check():
    a = Bookmark("a", 4, 3, 2)
    b = Bookmark("b", 4, 3, 2)
    c = Bookmark("c", 1, 2, 2)
    menu = ReadingMenu("pick", (a, b))
    assert solve(menu, "pick", 2, (b, c, a)) == b
    assert solve(menu, "pick", 1, (a,)) == a
    assert solve(menu, "old", 0, ()) == "ignore"
    assert solve(menu, "old", 1, (a, b)) == "ignore"
    for index in (0, -1, 3, True, 1.0):
        assert solve(menu, "pick", index, (a, b, c)) == "invalid"
    assert solve(menu, "pick", 2, (a, c)) == "refresh"
    for changed in (replace(b, revision=5), replace(b, total=4), replace(b, next_page=3)):
        assert solve(menu, "pick", 2, (a, changed)) == "refresh"
        assert solve(menu, "pick", 1, (changed, a)) == a
