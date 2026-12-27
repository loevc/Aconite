"""LAB-161 · 更正报告时区分结论改变与引用改变。

order 是唯一条目 ID 的显示顺序。old 存放上次实际引用的一组依据，
没有键表示之前没有该条目。choices 为每个条目提供已排序的最小支持集
元组，空元组表示已无依据。输入均有效，不修改输入。

按 order 返回 Revision 元组。旧引用仍是可选组合时原样保留，动作 keep，
即使现在有更短的选择。旧引用失效但仍有选择时用第一组，动作 recite。
旧条目失去所有依据则 withdraw，refs 为 frozenset()。新获支持的条目
用第一组，动作 add。新旧都无依据时省略。空集合本身也可以是一组依据。
提示　类比 Go map 读取时的第二个返回值，区分键不存在和空值。
复盘　为什么只比较新旧报告文字会漏掉一次重要更正？
"""

from .corrections import Revision

HOOK = "revise_claims"
Facts = frozenset[str]


def solve(order: tuple[str, ...], old: dict[str, Facts],
          choices: dict[str, tuple[Facts, ...]]) -> tuple[Revision, ...]:
    raise NotImplementedError("TODO LAB-161")


def check():
    a, bc, empty = frozenset("a"), frozenset("bc"), frozenset()
    old = {"y": a, "z": bc, "x": a}
    choices = {"x": (), "y": (bc,), "z": (a, bc), "n": (a, bc), "u": ()}
    original = old.copy(), choices.copy()
    assert solve(("n", "z", "u", "x", "y"), old, choices) == (
        Revision("n", "add", a), Revision("z", "keep", bc),
        Revision("x", "withdraw", empty), Revision("y", "recite", bc))
    assert original == (old, choices)
    assert solve(("e",), {"e": empty}, {"e": (empty,)}) == (Revision("e", "keep", empty),)
    assert solve(("e",), {}, {"e": (empty,)}) == (Revision("e", "add", empty),)
    assert solve((), {}, {}) == ()
