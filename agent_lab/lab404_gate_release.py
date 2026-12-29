"""LAB-404 联合诊断发布前复核

此函数只返回决策，不执行任何发送。snapshot 是分析版本，current 是发布前
重读的版本。claim 来自 403。visible 是此刻允许引用的编号，None 表示权限
不可确认。按以下优先级返回字符串，便于调度器选择下一步。
1. 权限不可确认，或已有 claim 中任一引用不再可见，返回 "deny"。
2. 版本不同返回 "refresh"，不复用旧结论。
3. 审核 audit 非 "ok" 或 claim 为 None，返回 "hold"。
4. 仅 "meets"、"below" 且有引用时返回 "release"，否则 "hold"。
输入类型可信。不得把引用编号拼到拒绝原因中。

提示：把它看作 Java 服务写入前的最后一道校验。复盘：真实发送若发生
在检查之后，还需要什么机制处理检查与写入之间的版本变化？
"""

HOOK = "gate_release"


def solve(snapshot: int, current: int, audit: str, claim: tuple[str, tuple[str, ...]] | None,
          visible: frozenset[str] | None) -> str:
    raise NotImplementedError("TODO LAB-404")


def check():
    claim = ("meets", ("db", "pool"))
    all_ids = frozenset(("pool", "db", "extra"))
    assert solve(7, 7, "ok", claim, all_ids) == "release"
    assert solve(7, 7, "ok", ("below", ("db",)), all_ids) == "release"
    assert solve(7, 8, "ok", claim, all_ids) == "refresh"
    assert solve(7, 8, "tie", None, all_ids) == "refresh"
    assert solve(7, 8, "tie", claim, frozenset(("db",))) == "deny"
    assert solve(7, 7, "ok", None, None) == "deny"
    assert solve(7, 7, "expanded", claim, all_ids) == "hold"
    for bad in (None, ("uncertain", ("db",)), ("meets", ()), ("cause", ("db",))):
        assert solve(7, 7, "ok", bad, all_ids) == "hold"
