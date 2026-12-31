"""LAB-555 只撤回一条要求，哪些选择能让原预算重新可行？

review 要求复查，keep 要求保留，均为非负证据编号集合，允许重叠。
explain 接收这两个 frozenset，在同一份预算和证明下，可行返回 None，
否则返回非空冲突链（编号元组）。单练使用模拟回调，无需完成前题。

链的起点和终点各有一个强制状态，分别来自该编号的用户要求或不可
撤销的预算限制。中间推导只依赖固定证明。因此，只要两个端点上的
要求都没动，这条冲突就仍存在。单点链允许起终点相同。你不知道
各编号属于哪一侧，也不能假定移除某条要求会消除其他冲突。

若原要求可行，返回 None。否则返回 frozenset，包含所有能单独撤回
并恢复可行性的 ("review", 编号) 或 ("keep", 编号)。无解返回空集合。
只能试算，不替用户撤回。每次试算相对原要求最多删一条。首次查询
必须使用原要求，总调用最多 5 次，不重复查询，回调异常原样传播。

提示　类比 Go 后端用只读试算接口验证变更。区分要求类型与编号，
注意两种要求可能指向同一编号。复盘　为何只看一条链就能缩小候选
范围，却不能直接把链两端都作为建议？
"""

from collections.abc import Callable

HOOK = "suggest_peak_relief"
Ids = frozenset[int]
Explain = Callable[[Ids, Ids], tuple[int, ...] | None]


def solve(review: Ids, keep: Ids, explain: Explain) -> frozenset[tuple[str, int]] | None:
    raise NotImplementedError("TODO LAB-555")


def check():
    def run(review, keep, conflicts, expected):
        original = frozenset(review), frozenset(keep)
        seen = set()

        def explain(r, k):
            assert isinstance(r, frozenset) and isinstance(k, frozenset)
            assert (r, k) not in seen and len(seen) < 5
            assert r <= original[0] and k <= original[1]
            assert len(original[0] - r) + len(original[1] - k) == int(bool(seen))
            seen.add((r, k))
            for required, preserved, path in conflicts:
                if required <= r and preserved <= k:
                    return path
            return None

        result = solve(*original, explain)
        assert seen and result == expected
        assert result is None or isinstance(result, frozenset)

    run({1}, {2}, [], None)
    run({0}, {0}, [({0}, {0}, (0,))], {("review", 0), ("keep", 0)})
    run({8}, {8}, [({8}, set(), (8,))], {("review", 8)})
    chain = (set(), {1, 6}, (1, 5, 2, 6))
    run(range(10, 110), {1, 6}, [chain], {("keep", 1), ("keep", 6)})
    run(set(), {1, 5, 6}, [(set(), {1, 5}, (1, 5)), chain], {("keep", 1)})
    run({7}, {1, 6}, [({7}, set(), (7,)), chain], set())
    run({5}, {1}, [({5}, {1}, (5, 2, 1))], {("review", 5), ("keep", 1)})

    error = RuntimeError("试算中断")

    def fail(r, k):
        raise error

    try:
        solve(frozenset(), frozenset(), fail)
    except RuntimeError as exc:
        assert exc is error
    else:
        raise AssertionError("试算失败不能当作无解")
