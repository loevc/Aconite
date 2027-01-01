"""LAB-624 合并后的报告逻辑自洽，但历史中真的出现过吗？

initial 是时点 0 的完整状态字典。report 是已去重的 (结论编号,
期望状态) 流，可只选部分结论。编号必须存在。batches 是按提交
顺序到达的批次流，每批也是一次性流，含 (结论编号, 修改前状态,
修改后状态)。状态均为 passed、failed、ready 或 skipped。这里
回放多轮复核，允许撤销通过、重新送审和原值重写，无需完成前题。

第 t 批整体生效后才是时点 t，从 1 开始，空批也占一个时点。
每批内编号必须已知且不重复，修改前状态必须与上一时点一致。
任一违规或报告编号未知都抛 ValueError，即使此前已匹配也须检查
后续历史。不修改 initial。只核对记录，不推断复核决策是否合理。

返回报告中所有状态同时匹配的全部时点，按时间升序压缩为互不
相邻的最大整数闭区间元组。包括时点 0。无匹配返回 ()，空报告
始终匹配。不能把同批两次修改之间的中间结果视作已提交状态。

各流只读一次，输入总长度 N 包含批次数，结论数 V。目标期望
时间 O(N+1)，除输出外空间 O(V+1)。提示　类比 Go 服务消费数据库
变更日志。维护与报告不符的结论数，哪些修改会改变这个计数？
复盘　同一报告可能先匹配、再失效、又匹配，为什么不能只记首尾？
"""

from collections.abc import Iterable

HOOK = "replay_claim_history"
Change = tuple[int, str, str]


def solve(
    initial: dict[int, str], report: Iterable[tuple[int, str]], batches: Iterable[Iterable[Change]],
) -> tuple[tuple[int, int], ...]:
    raise NotImplementedError("TODO LAB-624")


def check():
    ok, no, wait, skip = "passed", "failed", "ready", "skipped"
    start = {5: no, 9: skip, 7: ok}
    up = ((5, no, ok), (9, skip, wait))
    down = ((9, wait, skip), (5, ok, no))
    log = (up, (), ((9, wait, ok),), ((9, ok, wait),), down, up)

    def run(report, history=log):
        initial = start.copy()
        result = solve(initial, iter(report), (iter(batch) for batch in history))
        assert initial == start
        return result

    target = ((5, ok), (9, wait))
    assert run(target) == ((1, 2), (4, 4), (6, 6))
    assert run(((5, no),)) == ((0, 0), (5, 5))
    assert run(((5, ok), (9, skip))) == ()
    assert run(()) == ((0, 6),)
    assert run(((7, ok),), ()) == ((0, 0),)
    assert run(target, (up, ((7, ok, no),), ((5, ok, ok),))) == ((1, 3),)
    for report, history in (
        (((88, ok),), ()), ((), (((88, no, ok),),)),
        (target, (up, ((7, no, ok),))), (target, (up, up)),
        (target, (up, ((7, ok, no), (7, no, ok)))),
        ((), (((7, ok, ok), (7, ok, ok)),)),
    ):
        try:
            run(report, history)
        except ValueError:
            continue
        raise AssertionError("必须拒绝未知编号、批内重复或修改前状态不符")
