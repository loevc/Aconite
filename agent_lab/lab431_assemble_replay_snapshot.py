"""LAB-431 三项调度结果来自同一个快照吗？

同一回放轮次、同一模拟时刻，各计算器异步返回 (版本, 字段名, 值)。
current 是本次读取的权威版本。字段只有 status、pending、wake，类型分别为
字符串、区间元组、整数或 None。上游已校验类型。行可能乱序或重复。

完整检查本批，按以下优先级返回 (状态, 载荷)。
1. 只要看到比 current 更高的版本，返回 ("refresh", None)，要求重读版本。
2. 忽略所有旧版行。当前版本同一字段有不同值时返回 ("conflict", None)，
   即使其他字段未到也如此。完全相同的副本可以合并。
3. 当前版本缺少任一字段时返回 ("incomplete", None)。不能回退到完整旧版。
4. 否则返回 ("ready", (status, pending, wake))。只核对来源和完整性，
   业务含义由 LAB-430 另行检查。不要调用该题的 solve。

要求单次扫描，不修改输入。提示　类比 Go 的 map 查询，区分键不存在与
值恰好为零值。复盘　如果到齐第三项就提前返回，可能漏掉哪些后续证据？
"""

HOOK = "assemble_replay_snapshot"
Pending = tuple[tuple[str, int, int], ...]
Field = tuple[int, str, str | Pending | int | None]
Snapshot = tuple[str, Pending, int | None]


def solve(current: int, rows: tuple[Field, ...]) -> tuple[str, Snapshot | None]:
    raise NotImplementedError("TODO LAB-431")


def check():
    sealed = ((4, "wake", None), (4, "status", "sealed"), (4, "pending", ()))
    old = ((3, "wake", 0), (3, "wake", 2))
    assert solve(4, ()) == ("incomplete", None)
    assert solve(4, (*sealed[1:], *old)) == ("incomplete", None)
    assert solve(4, (*old, *sealed, *sealed[::-1])) == ("ready", ("sealed", (), None))
    assert solve(4, (*sealed, (4, "wake", 0))) == ("conflict", None)
    clash = ((4, "pending", ()), (4, "pending", (("a", 1, 1),)))
    assert solve(4, clash) == ("conflict", None)
    for batch in (sealed, clash):
        future = (*batch, (5, "status", "wait"))
        assert solve(4, future) == solve(4, future[::-1]) == ("refresh", None)
    # 版本一致即可交给业务层，即使业务层最终需要刷新。
    assert solve(4, (*sealed[1:], (4, "wake", 0))) == ("ready", ("sealed", (), 0))
