"""LAB-531 规划时独立的查询，执行时改走镜像，返回的读数还能采信吗？

root 是本次响应的来源节点名。parents(name) 从同一份内存快照中
读取该节点实际使用的直接上游，返回节点名元组。空元组表示已确认
的原始来源，None 表示记录缺失。重复边合法。allowed 是规划阶段
批准的独立节点集合，包含允许的入口。无需完成 LAB-530。

从 root 沿上游追溯，包括 root 自身。若可达节点全部获批、记录
完整且无环，返回实际可达节点的 frozenset。否则返回 None。无需
访问未使用的备用节点。禁止查询未获批节点的上游，每个节点最多
读取一次。回调异常原样传播。只核验来源，不能据此保证计数准确。

要求时间随可达节点和边数线性增长，能处理上万层镜像，不调整
递归限制。提示　类比 Java 的 ArrayDeque，显式保存进入和退出
节点的时机。复盘　为什么两条路径汇合到同一上游不一定有环？
"""

from collections.abc import Callable

HOOK = "check_receipt_lineage"


def solve(
    root: str, allowed: frozenset[str], parents: Callable[[str], tuple[str, ...] | None],
) -> frozenset[str] | None:
    raise NotImplementedError("TODO LAB-531")


def check():
    graph = {"r": ("a", "b", "a"), "a": ("s",), "b": ("s",), "s": (), "idle": ("idle",)}
    allowed = frozenset(graph)
    seen = set()

    def read(name):
        assert name not in seen and name != "idle"
        seen.add(name)
        return graph[name]

    actual = solve("r", allowed, read)
    assert isinstance(actual, frozenset) and actual == seen == {"r", "a", "b", "s"}
    assert solve("idle", allowed, graph.get) is None
    graph["s"] = ("a",)
    assert solve("r", allowed, graph.get) is None
    del graph["s"]
    assert solve("r", allowed, graph.get) is None
    graph["s"] = ("outside",)
    assert solve("r", allowed, graph.__getitem__) is None
    assert solve("outside", allowed, graph.__getitem__) is None
    chain = frozenset(map(str, range(12001)))
    assert solve("0", chain, lambda n: () if n == "12000" else (str(int(n) + 1),)) == chain
    error = OSError("快照读取失败")

    def broken(name):
        raise error

    try:
        solve("r", allowed, broken)
    except OSError as exc:
        assert exc is error
    else:
        raise AssertionError("读取异常必须原样传播")
