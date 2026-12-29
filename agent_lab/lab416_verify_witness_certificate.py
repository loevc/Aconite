"""LAB-416 怎样快速核验模型声称的最大独立引用数？

candidates 是支持快照的副本编号，可能重复。domains 将已登记编号映射到
(区域, 采集器)。仅候选中有登记的副本有效。模型提交两份材料，类型可信，
内容待验证。仅当以下条件全部成立时返回 True，否则返回 False。

1. chosen 是互不重复的有效副本编号，其区域互异、采集器也互异。
2. cover 是互不重复的 (类型, 名称)，类型仅限 "region" 和 "collector"。
   每个名称须出现在有效副本对应类型中。两类名称允许同名，仍是不同项。
3. 每个有效副本的区域或采集器至少有一个在 cover 中，包括未选的副本。
4. 两份材料的条目数相等。没有有效副本时，两份都为空才通过。

要求期望时间与输入总长度成线性关系。独立验收，不调用 LAB-415，
也不重新求最大匹配。任意符合条件的证明均应通过。

提示　把副本看作二分图中的边。类比 Java 服务核验调度结果，
可行分配提供下界，覆盖所有边的顶点集提供上界。
复盘　为什么上界比下界多一时，即使选出的引用已经最优也应拒绝这份证明？
"""

HOOK = "verify_witness_certificate"


def solve(candidates: tuple[str, ...], domains: dict[str, tuple[str, str]],
          chosen: tuple[str, ...], cover: tuple[tuple[str, str], ...]) -> bool:
    raise NotImplementedError("TODO LAB-416")


def check():
    domains = {"a": ("X", "X"), "b": ("X", "Y"), "c": ("Z", "X"),
               "d": ("X", "W"), "outside": ("T", "U")}
    ids = ("a", "b", "b", "c", "d", "missing")
    pair = ("b", "c")
    rx, cx = ("region", "X"), ("collector", "X")
    proof = (rx, cx)
    assert solve(("missing",), domains, (), ()) is True
    assert solve(ids, domains, pair, proof) is True
    assert solve(ids[::-1], domains, ("c", "d"), proof[::-1]) is True
    assert solve(ids, domains, pair, (rx, ("region", "Z"))) is True
    for chosen in (("a", "b"), ("a", "c"), ("b", "b"), ("b", "outside"),
                   ("b", "missing"), ("a",)):
        assert solve(ids, domains, chosen, proof) is False
    for cover in ((cx, ("collector", "Y")), (rx, rx), (rx, ("zone", "Z")),
                  (rx, ("collector", "U")), (*proof, ("collector", "Y"))):
        assert solve(ids, domains, pair, cover) is False
    assert solve(ids, domains, (), ()) is False
