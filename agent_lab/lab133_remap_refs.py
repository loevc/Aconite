"""LAB-133 · 改变证据排列，保留草稿语义。

order 从左到右列出新表每行对应的旧行号，必须恰好是 1 到 len(order)
的排列。draft.refs 是旧表中按语义顺序引用的行号，数量任意，允许重复。
返回 Draft，仅替换为新表行号，不改变引用顺序和其他字段。空排列只允许
空引用。两处行号均只接受真正的 int。非法排列或引用抛 ValueError。
提示　类比 Go 中重排切片后更新索引。写出新表的第 1 行原来在哪里。
复盘　只测试倒序，能发现把映射方向写反的问题吗？
"""

from .comparison import Draft

HOOK = "remap_refs"


def solve(draft: Draft, order: tuple[int, ...]) -> Draft:
    raise NotImplementedError("TODO LAB-133")


def check():
    draft = Draft((3, 1, 3), "relative", -12, "unknown")
    moved = solve(draft, (2, 3, 1))
    assert moved == Draft((2, 3, 2), "relative", -12, "unknown")
    assert solve(moved, (3, 1, 2)) == draft
    empty = Draft((), "points", 0)
    assert solve(empty, ()) == empty
    for order, refs in (((1, 1), ()), ((0, 1), ()), ((True,), (1,)), ((2,), ()),
                        ((1,), (True,)), ((1,), (0,)), ((1,), (2,)), ((), (1,))):
        try:
            solve(Draft(refs, "points", 0), order)
        except ValueError:
            continue
        raise AssertionError(f"未拒绝 {order=} {refs=}")
