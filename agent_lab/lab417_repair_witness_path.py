"""LAB-417 一条引用被撤销后，怎样用最少的替换补回一份证据？

live 是仍支持快照的副本编号，可能重复、乱序。domains 将副本映射到
(区域, 采集器)。只允许使用既在 live 中又有登记的副本。chosen 是当前
仍有效的独立引用，保证编号不重复、区域互异、采集器互异。

返回一条最短增广路径，按行走顺序列出副本编号元组。起点为任一未被
chosen 占用的区域，终点为任一未占用的采集器。沿未选副本从区域走向
采集器，沿已选副本从采集器走回区域。两类节点即使同名也互相独立。
路径上未选的加入，已选的移除，整体一次生效。长度相同时取完整编号
元组中字典序最小者。无法补回返回 None。不要改变输入或依赖其他题。

提示　类比 Go 服务调度空闲资源。多源广度优先搜索时，第一条边的
编号和起点区域名的排序未必相同。用前驱记录还原路径，避免枚举全部路径。
复盘　为什么逐条发布路径上的变更，可能让报告短暂出现重复采集器？
"""

HOOK = "repair_witness_path"


def solve(live: tuple[str, ...], domains: dict[str, tuple[str, str]],
          chosen: tuple[str, ...]) -> tuple[str, ...] | None:
    raise NotImplementedError("TODO LAB-417")


def check():
    edges = {"a": ("Z", "X"), "b": ("A", "X"), "c": ("B", "X"),
             "d": ("B", "Y"), "e": ("C", "Y"), "f": ("C", "Z"),
             "g": ("C", "Z"), "old": ("A", "W")}
    live = ("missing", "g", "b", "b", "f", "e", "d", "c", "a")
    chosen = ("e", "c")
    assert solve((), edges, ()) is None
    assert solve(("missing", "b", "a"), edges, ()) == ("a",)
    assert solve(("a", "b", "c", "d", "e"), edges, chosen) is None
    assert solve(live, edges, chosen) == ("a", "c", "d", "e", "f")
    assert solve(live[::-1], edges, chosen[::-1]) == ("a", "c", "d", "e", "f")
    assert solve((*live, "old"), edges, chosen) == ("old",)
    cycle = {"a": ("A", "1"), "b": ("B", "1"), "c": ("B", "2"),
             "d": ("C", "2"), "e": ("C", "1")}
    assert solve(tuple(cycle), cycle, ("b", "d")) is None
