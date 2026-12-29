"""LAB-418 修复计划生成后，怎样避免提交过期或不完整的引用？

模拟一次原子状态转换。expected 是规划时引用版本，current 是提交时版本。
chosen 是当前已登记、互相独立的引用元组，顺序不限。domains 将编号映射为
(区域, 采集器)，live 是此刻仍获准使用的编号。授权变化不一定改变引用版本。
path 是模型提出的副本编号序列。按以下优先级返回 (状态, 版本, 引用元组)。

1. 版本不同返回 ("stale", current, chosen)，即使编号与规划时相同。
2. 校验失败返回 ("invalid", current, chosen)，保留原顺序。所有当前引用
   和路径项均须仍有授权且已登记。路径必须是一条非空、无重复顶点的增广路径。
   从空闲区域出发，沿未选副本走向采集器，沿已选副本走回区域，交替连接，
   最终停在空闲采集器。两类顶点分别命名。无需验证最短性。
3. 通过后同时加入路径中未选的副本、移除路径中已选的副本，保留其余引用。
   返回 ("applied", current + 1, 按字典序升序排列的新引用元组)。

只计算结果，不改输入，不调用 LAB-417。失败保留的状态仅供重新规划，
不表示其中的引用仍可发布。提示　类比 Java 乐观锁，分别检查版本和证据。
复盘　为什么只核验最终引用集合，可能接受方向颠倒的路径？
"""

HOOK = "apply_witness_repair"


def solve(expected: int, current: int, live: tuple[str, ...], domains: dict[str, tuple[str, str]],
          chosen: tuple[str, ...], path: tuple[str, ...]) -> tuple[str, int, tuple[str, ...]]:
    raise NotImplementedError("TODO LAB-418")


def check():
    domains = {"z": ("N", "Z"), "m": ("W", "Y"), "a": ("E", "Y"),
               "b": ("W", "X"), "c": ("E", "X"), "d": ("Z", "N")}
    original = domains.copy()
    live = tuple(domains)
    chosen = ("z", "m")
    path = ("a", "m", "b")
    assert solve(5, 7, (), domains, chosen, ()) == ("stale", 7, chosen)
    for bad in ((), ("a",), ("b",), ("m",), ("a", "m"), path[::-1],
                ("c", "m", "b"), ("a", "m", "a"), ("unknown",)):
        assert solve(7, 7, live + ("unknown",), domains, chosen, bad) == ("invalid", 7, chosen)
    for revoked in ("z", "m", "a", "b"):
        allowed = tuple(key for key in live if key != revoked)
        assert solve(7, 7, allowed, domains, chosen, path) == ("invalid", 7, chosen)
    assert solve(7, 7, live, domains, chosen, ("d",)) == ("applied", 8, ("d", "m", "z"))
    updated = ("a", "b", "z")
    assert solve(7, 7, live, domains, chosen, path) == ("applied", 8, updated)
    assert solve(7, 8, live, domains, updated, path) == ("stale", 8, updated)
    assert domains == original
