"""LAB-109 · 在把日志交给模型前，只选出完成任务需要且允许展示的字段。

fields 是原始字段名元组，可能重复。allowed 是受信配置，requested 来自本次任务。
要求字段实际存在、明确允许、且本次需要。名字大小写精确匹配，按第一次出现的
顺序去重，返回字段名元组。没有可展示字段时返回空元组。不要推断相似名称。
函数看不到字段值，运行时按你选出的键构造新对象。
提示　类比 Java 后端从实体投影到 DTO。想想表里刚新增的列默认应如何处理。
复盘　若允许展示的 code 将来变成自由文本，仅按字段名过滤还够吗？
"""

HOOK = "expose"


def solve(fields: tuple[str, ...], allowed: frozenset[str],
          requested: frozenset[str]) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-109")


def check():
    fields = ("z", "note", "a", "a", "A", "debug", "z", "extra")
    allowed = frozenset({"z", "a", "debug", "missing"})
    requested = frozenset({"a", "A", "z", "note", "extra", "missing"})
    assert solve(fields, allowed, requested) == ("z", "a"), "顺序、去重和默认拒绝"
    assert solve(fields, allowed, frozenset({"A"})) == ()
    assert solve(fields, frozenset(), requested) == ()
    assert solve((), allowed, requested) == ()
    assert solve(fields, allowed, frozenset()) == ()
