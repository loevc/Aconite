"""LAB-169 · 只带上本轮工具实际需要的共享参数定义。

roots 是所选工具直接引用的定义 ID，可能重复。defs 中每个 Definition
还可能引用其他定义。返回从 roots 可达的全部 ID，去重后按字典序排列
成元组。教学协议通过 ID 复用定义，允许自引用和环，不递归展开文本。
遇到可达的缺失定义抛 ValueError。忽略未引用的坏定义。不改输入。
提示　类比 Java 服务依赖图，先决定哪些节点已访问，再沿引用继续查找。
复盘　为什么分别算完每个工具的字节数再求和，可能高估组合的成本？
"""

from .tool_menu import Definition

HOOK = "schema_refs"


def solve(roots: tuple[str, ...], defs: dict[str, Definition]) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-169")


def check():
    catalog = {"z": Definition("入口", ("a", "b")), "a": Definition("甲", ("b",)),
               "b": Definition("乙", ("a",)), "x": Definition("循环", ("x",)),
               "bad": Definition("断链", ("absent",))}
    original = catalog.copy()
    assert solve((), catalog) == ()
    assert solve(("z", "a", "z"), catalog) == ("a", "b", "z")
    assert solve(("x",), catalog) == ("x",)
    assert catalog == original
    for roots in (("absent",), ("z", "bad")):
        try:
            solve(roots, catalog)
        except ValueError:
            continue
        raise AssertionError("所有可达定义都必须存在")
