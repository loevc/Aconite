"""LAB-545 每条新证据单独都符合报告，合在一起却矛盾，应该引用哪些？

ids 是互异的非负证据编号元组。feasible(编号集合) 表示只采纳这些
新证据时，是否仍有一种结果能让原报告成立。回调接收 frozenset，
确定且满足单调性：已有矛盾时，加入更多证据不能恢复可行性。
回调异常原样传播。单练使用内存样例，无需完成 LAB-544。

先检查全集。若可行返回 None。否则按编号从大到小，每次从当前
集合试删一条，仅当删除后仍有矛盾才永久删去。返回最终保留编号
的升序元组。若原报告自身就不可能成立，返回 ()。每个集合最多
查询一次，调用总数不超过 len(ids) + 1。只精简引用，不改原始证据。

提示　类比 Go 中逐次缩小失败用例，注意每次都从最新集合出发。
复盘　为什么已判定不可删的证据无需再次尝试？这样的结果一定是
所有矛盾集合中条数最少的吗？
"""

from collections.abc import Callable

HOOK = "reduce_peak_conflict"


def solve(
    ids: tuple[int, ...], feasible: Callable[[frozenset[int]], bool],
) -> tuple[int, ...] | None:
    raise NotImplementedError("TODO LAB-545")


def check():
    def run(ids, conflicts, expected):
        seen = set()

        def feasible(group):
            assert isinstance(group, frozenset) and group <= set(ids)
            assert group not in seen and len(seen) <= len(ids)
            seen.add(group)
            return not any(core <= group for core in conflicts)

        assert solve(ids, feasible) == expected
        assert frozenset(ids) in seen
        if expected is None:
            assert len(seen) == 1

    run((), (), None)
    run((), (set(),), ())
    run((7, 1), (), None)
    run((7, 1), (set(),), ())
    run((7, 0, 3, 9), ({7, 3}, {0, 9}), (3, 7))
    run((4, 8, 1, 2), ({8}, {1, 2, 4}), (1, 2, 4))
    run(tuple(range(200)), ({0, 199},), (0, 199))
    error = OSError("复核中断")

    def broken(group):
        if not group:
            raise error
        return False

    try:
        solve((1,), broken)
    except OSError as exc:
        assert exc is error
    else:
        raise AssertionError("复核异常应原样传播")
