"""LAB-589 用有限次查询找出所有极小风险区间。

steps 是一次性流，按严格升序列出 N 个有报价的非终点步骤。
原方案可行。query(lo, hi) 独立撤回闭区间内所有报价，返回
最低费用增量（非负整数），无解返回 None。两个端点都必须
来自 steps，且 lo<=hi。区间扩大时增量不会下降，None 视为
正无穷。只依赖这个单调性，单练提供内存查询器，无需完成 LAB-588。

增量严格超过非负整数 cap 或无解，称为有风险。若一个风险区间
的所有非空真子区间都安全，称它极小。返回所有极小风险区间的
(lo, hi, 增量或 None) 元组组成的元组，按 lo 升序。区间可以
重叠，单点也可能有风险。空流返回 ()，不发起查询。

步骤可达 10**15。除查询内部开销外，时间和空间均为 O(N)，
最多调用 max(0, 2*N-1) 次 query，包含为输出获取增量的调用。

提示　类比 Go 服务调用昂贵的只读评估接口。若固定右端，逐个
丢掉左端报价，风险一旦消失还会回来吗？保留最后一次有风险
的读数，想想如何证明左右端各移动一次就够了。
复盘　为何只返回全局最短的一段会漏掉独立风险？
"""

from collections.abc import Callable, Iterable

HOOK = "critical_quote_ranges"


def solve(
    steps: Iterable[int], query: Callable[[int, int], int | None], cap: int,
) -> tuple[tuple[int, int, int | None], ...]:
    raise NotImplementedError("TODO LAB-589")


def check():
    def run(steps, cap, expected):
        positions = {t: i for i, t in enumerate(steps)}
        remaining = max(0, 2 * len(steps) - 1)

        def query(lo, hi):
            nonlocal remaining
            remaining -= 1
            assert remaining >= 0, "超过查询次数上限"
            assert lo in positions and hi in positions and lo <= hi
            if lo <= 20 <= hi:
                return None
            return positions[hi] - positions[lo] + 1

        assert solve(iter(steps), query, cap) == expected

    run((), 0, ())
    run((1,), 1, ())
    run((20,), 100, ((20, 20, None),))
    run((1, 4, 9, 20, 10**15), 1, ((1, 4, 2), (4, 9, 2), (20, 20, None)))
    run((1, 4, 9, 20, 30), 2, ((1, 9, 3), (20, 20, None)))
    run((1, 4, 9), 0, ((1, 1, 1), (4, 4, 1), (9, 9, 1)))
    run(tuple(range(100, 200)), 99, ((100, 199, 100),))

    def weighted(lo, hi):
        return sum(w for t, w in ((1, 5), (3, 0), (8, 4), (9, 7)) if lo <= t <= hi)

    assert solve(iter((1, 3, 8, 9)), weighted, 5) == ((1, 8, 9), (9, 9, 7))
