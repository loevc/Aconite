"""LAB-420 提交超时后，Agent 可以向值班同事报告什么？

outcome 为对账结果。revision 是请求预期写入的目标版本，current 是
准备报告时重新读取的版本。refs 是该次修复拟引用的副本编号，verified
表示该版本的独立性证明是否通过。visible 为当前允许展示的编号集合，
None 表示权限未知。输入类型可信。本题独立完成，只返回 (状态, 引用元组)。

按优先级处理，只有 current 状态可以返回引用，其余一律返回空元组。
1. 权限未知或任一引用不可见，返回 "redacted"，不披露部分编号。
2. 对账为 wait、retry 或 gap，返回 "pending"。superseded 返回 "replaced"。
   其他非 applied 结果（包括未知状态）返回 "review"。
3. 已确认 applied 但 current 小于 revision，快照矛盾，返回 "review"。
   current 大于 revision 返回 "historical"，仅确认历史提交事实。
4. 版本相同，但证明未通过、引用为空或含重复编号，返回 "review"。
5. 其余返回 "current" 和按字典序升序排列的全部引用。

提示　类比 Java 服务生成响应 DTO，先考虑哪些分支允许填充引用字段。
复盘　成功日志、独立性证明和当前查看权限各能证明什么？
"""

HOOK = "summarize_witness_repair"


def solve(outcome: str, revision: int, current: int, refs: tuple[str, ...],
          verified: bool, visible: frozenset[str] | None) -> tuple[str, tuple[str, ...]]:
    raise NotImplementedError("TODO LAB-420")


def check():
    refs = ("z", "a")
    visible = frozenset(("a", "z", "other"))
    assert solve("applied", 8, 8, refs, True, visible) == ("current", ("a", "z"))
    assert solve("applied", 8, 9, refs, False, visible) == ("historical", ())
    assert solve("applied", 8, 7, refs, True, visible) == ("review", ())
    assert solve("wait", 8, 9, refs, False, None) == ("redacted", ())
    assert solve("applied", 8, 9, refs, True, frozenset({"z"})) == ("redacted", ())
    for ids, valid in ((refs, False), ((), True), (("a", "a"), True)):
        assert solve("applied", 8, 8, ids, valid, visible) == ("review", ())
    for outcome in ("wait", "retry", "gap"):
        assert solve(outcome, 8, 7, refs, True, visible) == ("pending", ())
    for outcome in ("unknown", "conflict", "unexpected"):
        assert solve(outcome, 8, 8, refs, True, visible) == ("review", ())
    assert solve("superseded", 8, 9, refs, True, visible) == ("replaced", ())
