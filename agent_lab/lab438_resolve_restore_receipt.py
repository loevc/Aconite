"""LAB-438 发布响应丢失，查询副本没有回执，可以断定发布失败吗？

每次恢复分配唯一正整数序号，按序号封账。closed 是副本已完整同步的
连续封账上界，封账后该序号不能再发布。trimmed 是已清理的最大序号，
0 <= trimmed <= closed。副本只为成功发布保存回执，可能提前看见
closed 之后的零散记录。清理后缓存中也可能残留旧条目。

receipts 将序号映射到 (请求目标, 发布结果)。目标把流名映射到目标游标，
结果把流名映射到发布当时的 (代号, 游标)。同一序号绑定同一份请求，
目标字典按内容比较，顺序无关。输入类型可信。返回 (状态, 结果或 None)。

1. 序号不超过 trimmed 返回 expired，不能依赖残留记录。
2. 序号超过 closed 返回 pending，不能依据尚未封账的记录下结论。
3. 在可查窗口内，缺少回执返回 unpublished，目标不符返回 conflict。
4. 命中相同目标返回 confirmed 及原始发布结果的独立副本。
其余状态均不附结果。不得修改输入、重新发布或枚举序号区间。

提示　类比 Go 服务查询只读副本。最大可见序号与连续封账上界有什么区别？
错误认定失败可能触发第二次恢复，覆盖 Agent 刚收集的观察。
复盘　若副本收到乱序的封账通知，怎样安全推进连续上界？
"""

HOOK = "resolve_restore_receipt"
Targets = dict[str, int]
Result = dict[str, tuple[int, int]]
Receipts = dict[int, tuple[Targets, Result]]


def solve(trimmed: int, closed: int, receipts: Receipts, sequence: int,
          targets: Targets) -> tuple[str, Result | None]:
    raise NotImplementedError("TODO LAB-438")


def check():
    from copy import deepcopy

    targets = {"tools": 3, "report": 1}
    result = {"tools": (5, 3), "report": (3, 1)}
    n = 10**15
    receipts = {i: (targets, result) for i in (2, 3, n, n + 1)}
    before = deepcopy(receipts)
    assert solve(2, n, receipts, 2, targets) == ("expired", None)
    assert solve(2, 2, receipts, 1, targets) == ("expired", None)
    assert solve(2, n, receipts, n + 1, targets) == ("pending", None)
    assert solve(0, 0, {}, 1, targets) == ("pending", None)
    assert solve(2, n, receipts, n - 1, targets) == ("unpublished", None)
    assert solve(2, n, receipts, 3, {"tools": 3}) == ("conflict", None)
    assert solve(2, n, receipts, 3, {**targets, "tools": 4}) == ("conflict", None)
    assert solve(2, n, receipts, 3, targets) == ("confirmed", result)
    query = {"report": 1, "tools": 3}
    status, saved = solve(2, n, receipts, n, query)
    assert status == "confirmed" and saved == result
    saved.clear()
    assert receipts == before and query == targets
