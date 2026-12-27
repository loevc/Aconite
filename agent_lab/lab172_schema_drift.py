"""LAB-172 哪些工具需要重新展示？

工具入口 roots 固定。定义新增、删除或值改变都算变更，值包括说明和有序 refs。
只要入口沿引用能到达变更点，就返回该工具名。按字典序去重输出元组。
允许环和悬空引用，两个版本都缺失的同名定义本身没有变更。输入只读。

提示：想想 Go 构建缓存。若只改了底层包，怎样沿反向依赖找到所有调用方？
复盘：仅比较入口名称会漏掉什么？整张表只用一个版本号会多刷新哪些工具？
"""

from .tool_menu import Definition

HOOK = "schema_drift"


def solve(roots: dict[str, tuple[str, ...]], before: dict[str, Definition],
          after: dict[str, Definition]) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-172")


def check():
    roots = {"z": ("a", "b"), "x": ("b",), "y": ("c",), "empty": ()}
    old = {"a": Definition("A", ("b",)), "b": Definition("B", ("a", "id")),
           "c": Definition("C")}
    new = dict(old, id=Definition("主机"))
    assert solve(roots, old, dict(reversed(old.items()))) == ()
    assert solve(roots, old, new) == ("x", "z")
    assert solve(roots, new, old) == ("x", "z")
    assert solve(roots, old, dict(old, b=Definition("B", ("id", "a")))) == ("x", "z")
    assert solve(roots, old, dict(old, c=Definition("时间"))) == ("y",)
    assert solve(roots, old, dict(old, note=Definition("备注"))) == ()
