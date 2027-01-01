"""LAB-623 各页都通过校验，合并后的诊断状态就一定自洽吗？

report 按行给出 (结论编号, 旧状态)，行号从 0 开始。同一结论可在
不同页重复出现。deps 按结论编号列出全部直接前置结论编号元组，
覆盖报告中全部且仅有的结论，引用合法、无环。旧状态可能来自
不同历史时点。targets 是计划内待复核行号元组，合法且无重复。
updates 是乱序的 (行号, 复核状态) 流，必须恰好覆盖每个目标一次。
两条流各读一次，无需完成 LAB-622。

先按行号替换所有目标，未指定行保留原状态。再检查同一结论的
所有出现位置状态一致。若有任一直接前置尚未 passed，结论必须
是 skipped。全部前置均已 passed 时只能是 passed、failed 或
ready。ready 表示原先跳过、现可送审，无前置的结论不可能是
ready。这里只检查当前快照的约束，不证明它曾实际发生。

任一校验失败抛 ValueError，不能自动修正或返回部分结果。成功时
按结论在报告中首次出现的顺序，返回去重后的 (结论编号, 状态)
元组组成的元组。不要改写原报告。

总输入长度 N，目标期望时间和空间 O(N+1)。提示　类比 Java 服务
在事务提交时检查约束。先区分行号和结论编号，再考虑何时才能
判断多行是否冲突。复盘　若只检查更新行，会漏掉哪些旧结论？
"""

from collections.abc import Iterable

HOOK = "merge_claim_states"
State = tuple[int, str]


def solve(
    report: Iterable[State], deps: dict[int, tuple[int, ...]],
    targets: tuple[int, ...], updates: Iterable[State],
) -> tuple[State, ...]:
    raise NotImplementedError("TODO LAB-623")


def check():
    assert solve(iter(()), {}, (), iter(())) == ()
    report = ((9, "skipped"), (5, "failed"), (2, "passed"), (5, "failed"))
    deps = {2: (), 5: (), 9: (2, 5)}

    def run(ids, *updates):
        return solve(iter(report), deps, ids, iter(updates))

    assert run(()) == report[:3]
    passed = ((3, "passed"), (1, "passed"))
    assert run((0, 1, 3), *passed, (0, "ready")) == (
        (9, "ready"), (5, "passed"), (2, "passed"))
    assert run((0, 1, 3), (0, "failed"), *passed)[0] == (9, "failed")
    assert run((0, 1, 3), (0, "passed"), *passed)[0] == (9, "passed")
    for ids, updates in (
        ((1,), ((1, "passed"),)), ((1, 3), passed),
        ((1, 2), ((1, "passed"), (2, "failed"))),
        ((0,), ((0, "passed"),)), ((0,), ((0, "failed"),)), ((0,), ((0, "ready"),)),
        ((2,), ((2, "ready"),)), ((2,), ((2, "unknown"),)),
        ((1,), ()), ((), ((2, "passed"),)), ((1,), ((1, "failed"), (1, "failed"))),
        ((1,), ((-1, "failed"),)),
    ):
        try:
            run(ids, *updates)
        except ValueError:
            continue
        raise AssertionError("目标覆盖、重复结论或前置状态不一致")
