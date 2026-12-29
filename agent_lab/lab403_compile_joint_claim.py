"""LAB-403 编译可追溯的覆盖结论

可信 status 来自 398，required 是非空、不重复的证据编号元组。
proposal 是模型建议的 (声明类型, 引用编号元组)。只允许 always 对应
"meets"、never 对应 "below"、mixed 对应 "uncertain"。conflict 或未知
状态不可报告。任何其他类型（包括 "root_cause"）都拒绝。
引用与 required 必须恰好一一对应，顺序不限。通过则返回
(声明类型, 按字典序排序的引用元组)，拒绝则返回 None。

提示：类比 Java DTO 白名单。模型输出不能修改可信来源清单。
复盘：即使所有偏移都达标，能否据此认定慢查询耗尽了连接池？
"""

HOOK = "compile_joint_claim"


def solve(status: str, required: tuple[str, ...],
          proposal: tuple[str, tuple[str, ...]]) -> tuple[str, tuple[str, ...]] | None:
    raise NotImplementedError("TODO LAB-403")


def check():
    ids = ("pool", "db")
    for status, kind in (("always", "meets"), ("never", "below"), ("mixed", "uncertain")):
        assert solve(status, ids, (kind, ids)) == (kind, ("db", "pool"))
    for kind, refs in (("root_cause", ids), ("below", ids), ("meets", ("pool",)),
                       ("meets", (*ids, "db")), ("meets", (*ids, "other"))):
        assert solve("always", ids, (kind, refs)) is None
    assert solve("conflict", ids, ("uncertain", ids)) is None
    assert solve("unknown", ids, ("meets", ids)) is None
