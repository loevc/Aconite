"""LAB-546 一次复核只能发现一组矛盾，怎样找出费用最低的复查计划？

costs 把非负证据编号映射到正整数复查费用。计划中的证据暂不采纳，
只在内存里模拟。core(剩余编号的 frozenset) 返回 None 表示剩余
证据可行，否则返回其中一组已足以造成矛盾的编号元组。任何包含
这组编号的集合都不可行。空元组表示报告自身矛盾。回调确定且
异常原样传播。无需完成 LAB-545。

从不复查任何证据开始。每次在待评估计划中按总费用、条数、升序
编号元组的字典序依次从小到大取一个，调用 core。若可行立即返回
该编号元组。否则仅为本次矛盾中的每个编号分别生成一个追加该编号
的计划。每个计划最多检查一次。没有可行计划返回 None。

提示　类比 Java PriorityQueue 的一致代价搜索。为什么任何可行的
扩展都得包含本次矛盾中的至少一个编号？避免预先生成全部子集。
复盘　暂不采纳某条证据能恢复一致，能据此断言该证据错误吗？
"""

from collections.abc import Callable

HOOK = "plan_peak_rechecks"


def solve(
    costs: dict[int, int], core: Callable[[frozenset[int]], tuple[int, ...] | None],
) -> tuple[int, ...] | None:
    raise NotImplementedError("TODO LAB-546")


def check():
    def run(costs, conflicts, expected, order):
        seen = []
        original = costs.copy()

        def core(remaining):
            assert isinstance(remaining, frozenset) and remaining <= original.keys()
            seen.append(tuple(sorted(original.keys() - remaining)))
            assert seen == order[:len(seen)]
            return next((c for c in conflicts if set(c) <= remaining), None)

        assert solve(costs, core) == expected
        assert costs == original and seen == order

    run({}, (), (), [()])
    run({1: 1}, ((),), None, [()])
    conflicts = ((1, 2), (2, 3))
    run({1: 2, 2: 3, 3: 2}, conflicts, (2,), [(), (1,), (2,)])
    run({1: 1, 2: 2, 3: 1}, conflicts, (2,), [(), (1,), (2,)])
    run({1: 1, 2: 5, 3: 1}, conflicts, (1, 3), [(), (1,), (1, 3)])
    run(dict.fromkeys(range(200), 1), ((99, 101),), (99,), [(), (99,)])
    run({1: 1, 2: 1, 3: 1}, ((1, 2), (1, 3), (2, 3), (1,), (2,), (3,)),
        (1, 2, 3), [(), (1,), (2,), (1, 2), (1, 3), (2, 3), (1, 2, 3)])
    error = OSError("复核中断")

    def broken(remaining):
        raise error

    try:
        solve({0: 1}, broken)
    except OSError as exc:
        assert exc is error
    else:
        raise AssertionError("不能将回调异常当作无解")
