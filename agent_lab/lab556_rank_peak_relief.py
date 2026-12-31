"""LAB-556 撤回一项还不够，怎样提出影响最小的组合建议？

review 和 keep 分别要求复查与保留，均为非负编号集合，允许重叠。
penalties 只列出允许建议撤回的原要求，键为 ("review", 编号) 或
("keep", 编号)，值为正整数影响分。未列出的要求不可撤回。影响分
用于比较建议，不改变原复查预算。limit 是最多撤回的条数，0 至 5。

explain 接收试算后剩余的两个 frozenset，在固定预算下可行返回
None，否则返回非空冲突链（编号元组）。只要链首、链尾编号上的
要求均未改变，这个冲突就仍在。单点链也有效。单练无需完成前题。

返回撤回要求按 Python 默认顺序排好的元组。依次最小化总影响分、
条数、元组字典序。原要求可行返回 ()，限制内无解返回 None。
只读试算，不修改输入或执行撤回。先查原要求，不得试删受保护要求
或超过条数限制。同一状态最多查询一次，异常原样传播。

提示　类比 Java PriorityQueue 按多个字段排序。一次冲突最多涉及
两个编号上的四种要求，可以据此限制分支。总查询次数不得超过
1 + 4 + ... + 4**limit。复盘　为什么每次只撤回当前最便宜的一项
可能让最终建议更贵？
"""

from collections.abc import Callable

HOOK = "rank_peak_relief"
Ids = frozenset[int]
Request = tuple[str, int]
Explain = Callable[[Ids, Ids], tuple[int, ...] | None]


def solve(
    review: Ids, keep: Ids, penalties: dict[Request, int], limit: int, explain: Explain,
) -> tuple[Request, ...] | None:
    raise NotImplementedError("TODO LAB-556")


def check():
    def run(review, keep, costs, limit, conflicts, expected):
        review, keep = frozenset(review), frozenset(keep)
        original = costs.copy()
        seen = set()

        def explain(r, k):
            assert isinstance(r, frozenset) and isinstance(k, frozenset)
            assert r <= review and k <= keep
            removed = {("review", i) for i in review - r} | {("keep", i) for i in keep - k}
            assert removed <= original.keys() and len(removed) <= limit
            assert seen or not removed
            assert (r, k) not in seen
            seen.add((r, k))
            assert len(seen) <= sum(4**i for i in range(limit + 1))
            for required, preserved, path in conflicts:
                if required <= r and preserved <= k:
                    return path
            return None

        result = solve(review, keep, costs, limit, explain)
        assert seen and costs == original and result == expected

    a, b, c = ("keep", 1), ("keep", 5), ("keep", 6)
    conflicts = [(set(), {1, 5}, (1, 5)), (set(), {1, 6}, (1, 2, 3, 6))]
    run([], [], {}, 0, [], ())
    run([], {1, 5, 6}, {a: 5, b: 1, c: 2}, 0, conflicts, None)
    run([], {1, 5, 6}, {a: 5, b: 1, c: 2}, 1, conflicts, (a,))
    run([], {1, 5, 6}, {a: 5, b: 1, c: 2}, 2, conflicts, (b, c))
    run([], {1, 5, 6}, {a: 3, b: 1, c: 2}, 2, conflicts, (a,))
    run([], {1, 5, 6}, {a: 4, b: 1, c: 6}, 2, conflicts, (a,))
    run([], {1, 5, 6}, {b: 1, c: 2}, 1, conflicts, None)
    run([], {1, 5, 6}, {c: 2}, 2, conflicts, None)
    run({1}, {1}, {("review", 1): 2, a: 2}, 1, [({1}, {1}, (1,))], (a,))
    noise = {("review", i): 1 for i in range(10, 110)}
    run(range(10, 110), {1, 5, 6}, noise | {b: 3, c: 4}, 2, conflicts, (b, c))

    error = RuntimeError("试算中断")

    def fail(r, k):
        raise error

    try:
        solve(frozenset(), frozenset(), {}, 1, fail)
    except RuntimeError as exc:
        assert exc is error
    else:
        raise AssertionError("不能把试算异常当成无解")
