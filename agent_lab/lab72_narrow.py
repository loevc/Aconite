"""LAB-72 · 同一条请求可能对应多个合法方案，不能默认挑第一个。

options 是有序且互异的允许方案。filters 只含 service 和 tool 中的零到两个字段。
同一字段允许多个值，符合任意一个即可；不同字段必须同时满足。缺少字段表示
不限制，显式空集合表示没有可接受值。精确区分大小写。保留原顺序，禁止扩充候选。
提示　类比 Java 查询构造器中的多个 IN 谓词。空集合和省略谓词的含义不同。
复盘　用户说“查 worker 的磁盘”时，如果没有这个探针，换成 api 会造成什么误导？
"""

from .clarify import Option

HOOK = "narrow"


def solve(options: tuple[Option, ...], filters: dict[str, frozenset[str]]) -> tuple[Option, ...]:
    raise NotImplementedError("TODO LAB-72")


def check():
    x, y, z = Option("b", "disk"), Option("a", "logs"), Option("b", "logs")
    rows = (x, y, z)
    assert solve(rows, {}) == rows
    assert solve(rows, {"service": frozenset({"b"})}) == (x, z)
    filters = {"service": frozenset({"b", "a"}), "tool": frozenset({"logs"})}
    assert solve(rows, filters) == (y, z), "字段内任选，跨字段同时成立"
    assert solve(rows, {"tool": frozenset()}) == (), "显式排除所有值"
    assert solve(rows, {"service": frozenset({"B"})}) == ()
    assert solve((), filters) == ()
