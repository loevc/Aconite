"""LAB-590 只复查少量区间，能证明 Agent 的风险清单没有漏报吗？

steps 按严格升序给出 N 个报价步骤。可信的 query(lo, hi) 返回
同时撤回闭区间内所有报价的最低费用增量（非负整数），无解
返回 None。只允许查询端点都在 steps 中且 lo<=hi 的区间。
区间扩大时增量不会下降，None 视为正无穷。cap 是非负整数。

增量严格大于 cap 或无解为有风险。若所有非空真子区间都安全，
该风险区间就是极小风险区间。report 是 Agent 给出的 K 条
(lo, hi, 增量或 None) 记录，字段类型可信，内容待核验。
只有清单按左端严格升序、恰好列出全部极小风险区间且每条增量
准确时才返回 True。重复、越界、反向、漏报和多报都返回 False。
两条输入流都只读一次。空步骤配空清单通过。无需完成 LAB-589。

独立核验最多调用 2*K+1 次 query，空步骤不能查询。先检查
端点合法性和左右端各自严格递增，任一不符不得查询。步骤可达
10**15。除查询内部开销外，时间和空间均为 O(N+K)。

提示　类比 Java 服务验收分页结果，逐条核对已有记录还缺少
覆盖性证据。想想不包含任何已报区间的连续范围，最多能向两边
扩到哪里。相邻两条报告共享端点时也要考虑它们之间的范围。
复盘　清单为空但步骤非空时，哪一次查询足以决定能否通过？
"""

from collections.abc import Callable, Iterable

HOOK = "verify_quote_frontier"


def solve(
    steps: Iterable[int], query: Callable[[int, int], int | None], cap: int,
    report: Iterable[tuple[int, int, int | None]],
) -> bool:
    raise NotImplementedError("TODO LAB-590")


def check():
    steps = (1, 3, 8, 10, 20, 10**15)
    full = ((1, 8, 7), (3, 10, 9), (20, 20, None))

    def run(report, expected, *, valid=True, cap=5, points=steps):
        remaining = 2 * len(report) + 1 if valid and points else 0

        def query(lo, hi):
            nonlocal remaining
            remaining -= 1
            assert remaining >= 0, "查询超限或结构未通过就发起查询"
            assert lo in points and hi in points and lo <= hi
            if lo <= 20 <= hi:
                return None
            return max((v for a, b, v in full[:2] if lo <= a and b <= hi), default=0)

        assert solve(iter(points), query, cap, iter(report)) is expected

    run((), True, points=())
    run((), True, points=tuple(range(100, 1100)))
    run((), False)
    run(full, True)
    run(full[1:], True, cap=7)
    run(full[::2], False)
    run(full[:-1], False)
    run(((1, 10, 9), full[2]), False)
    run(((1, 8, 8), *full[1:]), False)
    run(((1, 3, 0), *full[1:]), False)
    run((*full, full[-1]), False, valid=False)
    run(((1, 10, 9), (3, 8, 0)), False, valid=False)
    run(((8, 3, 7),), False, valid=False)
    run(((1, 4, 7),), False, valid=False)
    run(full[::-1], False, valid=False)
