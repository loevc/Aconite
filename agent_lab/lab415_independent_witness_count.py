"""LAB-415 三个副本都支持快照，最多能算几份独立证据？

candidates 是已确认支持同一快照的副本编号，可能重复、乱序。
domains 是可信登记表，映射副本编号到 (区域, 上游采集器)。
只考虑登记完整且出现在候选中的副本。缺少登记项的副本跳过，
表中已有的两个字段均为非空字符串。区域与采集器使用独立命名空间。

从中选尽量多的副本，使任意两个既不共享区域，也不共享采集器。
只返回最大数量，空集返回 0。不得修改输入。本题可独立于 LAB-414 完成。
要求多项式时间，不能枚举所有子集。每类标识最多 300 个。

提示　类比 Go 调度器给不同机房分配独占资源。把副本画成连接区域与
采集器的边。遇到占用时，原来的分配有没有可能让位给另一条边？
复盘　如果上游只给字典序最小的两个支持者，结论可能漏掉什么？
"""

HOOK = "independent_witness_count"


def solve(candidates: tuple[str, ...], domains: dict[str, tuple[str, str]]) -> int:
    raise NotImplementedError("TODO LAB-415")


def check():
    domains = {"a": ("A", "X"), "b": ("A", "Y"), "c": ("B", "X"),
               "d": ("B", "Z"), "e": ("C", "X"), "f": ("C", "X"),
               "g": ("X", "A")}
    original = domains.copy()
    assert solve((), domains) == 0
    assert solve(("missing", "e", "f", "e"), domains) == 1
    assert solve(("a", "g"), domains) == 2
    assert solve(("a", "b", "c"), domains) == 2
    # 三个区域和三个采集器都出现，但 B、C 只能用 X。
    blocked = {**domains, "z": ("A", "Z")}
    assert solve(("a", "b", "c", "e", "z"), blocked) == 2
    for order in (("a", "c", "b", "d", "e"), ("e", "d", "c", "b", "a")):
        assert solve(order, domains) == 3
    assert domains == original
    chain = {f"a{i}": (str(i), str(i)) for i in range(100)}
    chain.update({f"b{i}": (str(i), str(i + 1)) for i in range(100)})
    chain["last"] = ("100", "0")
    assert solve(tuple(chain), chain) == 101
