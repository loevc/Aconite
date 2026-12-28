"""LAB-266 哪些字段的版本变化足以阻止撤销？

edits 是 LAB-264 已排除值冲突、无变化和已恢复字段后的待写操作。
expected、current 分别为原编辑刚完成和现在的字段最后变更版，来自 LAB-265。
只检查待写字段。按操作顺序返回版本升高的所有字段名，任一命中会让运行时
暂停整批撤销。无操作返回空元组。不得修改输入。

版本必须是非负整数，排除 bool。待写字段重复、在任一版本表中缺失、版本无效
或倒退均抛 ValueError，即使此前已经发现冲突。操作本身合法。

提示：类比 Java 乐观锁，先明确这次 UPDATE 涉及哪些列。两张表可能还有其他列。
复盘：如果真正写入前又发生一次编辑，为什么这里的预览无法保证写入安全？
"""

from .preferences import Edit

HOOK = "stale_undo_slots"


def solve(edits: tuple[Edit, ...], expected: dict[str, int], current: dict[str, int]) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-266")


def check():
    style = Edit("style", "set", "列表")
    language = Edit("language", "inherit")
    edits = (style, language)
    original = {"language": 0, "style": 1}
    latest = {"language": 2, "style": 3}
    assert solve(edits, original, latest) == ("style", "language")
    assert solve(edits, original, original.copy()) == ()
    assert solve((style,), original, {"style": 1, "language": 2}) == ()
    assert solve(edits, original, {"style": 1, "language": 2}) == ("language",)
    assert solve((), {}, {}) == ()
    assert original == {"language": 0, "style": 1} and latest == {"language": 2, "style": 3}
    for batch, old, new in (
        ((style, style), original, latest), (edits, {"style": 1}, latest),
        (edits, original, {"style": 3}), (edits, latest, original),
        (edits, {"style": -1, "language": 0}, latest), (edits, original, {"style": 3, "language": True}),
    ):
        try:
            solve(batch, old, new)
        except ValueError:
            continue
        raise AssertionError("重复操作或不可信版本必须拒绝")
