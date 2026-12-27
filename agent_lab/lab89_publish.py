"""LAB-89 · 模型请求结束时，检查报告中的事实和结论能否同时成立。

claim 为模型断言的单个原因名。options 是 LAB-86 根据本轮全部观察得出的
候选名称，互不重复。unsupported 是 LAB-65 发现的缺报或无证据支持的字段。
按以下优先级返回一个字符串。字段有问题返回 unsupported；没有候选返回
unexplained；有候选但不含 claim 返回 contradicted；包含 claim 却不唯一
返回 ambiguous。仅当字段合格且唯一候选就是 claim 时返回 publish。
提示　类比 Java 服务中的多层校验。能证明某字段真实，不代表能证明因果关系。
复盘　如果允许输出带不确定性的报告，ambiguous 分支应怎样呈现证据和下一步？
"""

HOOK = "publish"


def solve(claim: str, options: tuple[str, ...], unsupported: tuple[str, ...]) -> str:
    raise NotImplementedError("TODO LAB-89")


def check():
    assert solve("b", ("b",), ()) == "publish"
    assert solve("b", ("b",), ("disk",)) == "unsupported"
    assert solve("b", (), ("logs",)) == "unsupported", "事实检查优先"
    assert solve("b", (), ()) == "unexplained"
    assert solve("b", ("a", "c"), ()) == "contradicted", "断言已被排除"
    assert solve("b", ("a", "b"), ()) == "ambiguous"
    assert solve("b", ("B",), ()) == "contradicted"
