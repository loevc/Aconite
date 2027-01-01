"""LAB-618 旧报告没有保存回执序号，几条状态可能来自同一时点吗？

last 是最后一个回执序号，合法整数时点为 0 到 last（含两端）。
report 是一次性 (原始编号, 报告所写状态) 流，可重复甚至互相矛盾。
编号都存在。只能用本地只读回调 lookup(时点, 原始编号) 查询真实
状态。历史固定，初始为 passed、failed 或 skipped。failed 可变为
passed，skipped 可先变 ready 再变 passed，每次变化在不同的整数
时点生效。允许长期停留，passed 不再变化。报告使用同样四种状态。

若所有行能同时成立，返回全部可行时点的闭区间 (最早, 最晚)，
否则返回 None。空报告返回 (0, last)。即使某行从未出现过所写
状态也要正确处理。只判断可能性，不断言报告实际生成的时间。
无需完成 LAB-617，不读取底层日志。

M 行报告，最多调用 M * (2 * (last + 1).bit_length() + 2) 次，
额外空间 O(1)。提示　类比 Go 的 sort.Search。状态相等这个条件
可能先假后真再假。怎样把它拆成两个单调边界？注意 failed 和
skipped 分属不同起点，不能仅凭进度相同就认定状态相同。
复盘　为什么每行都曾经成立，整份报告却可能从未成立？
"""

from collections.abc import Callable, Iterable

HOOK = "find_claim_window"


def solve(
    last: int, report: Iterable[tuple[int, str]], lookup: Callable[[int, int], str],
) -> tuple[int, int] | None:
    raise NotImplementedError("TODO LAB-618")


def check():
    def run(last, report, expected):
        remaining = len(report) * (2 * (last + 1).bit_length() + 2)

        def lookup(t, i):
            nonlocal remaining
            remaining -= 1
            assert remaining >= 0 and 0 <= t <= last
            if i == 5:
                return "failed" if t < 3 else "passed"
            if i == 9:
                return "skipped" if t < 3 else "ready" if t < 8 else "passed"
            if i == 2:
                return "skipped" if t < 8 else "ready"
            raise AssertionError("查询了未知任务")

        assert solve(last, iter(report), lookup) == expected

    run(0, (), (0, 0))
    run(0, ((5, "failed"),), (0, 0))
    run(2, ((5, "skipped"),), None)
    run(3, ((9, "ready"),), (3, 3))
    run(8, ((9, "failed"),), None)
    run(8, ((5, "failed"), (9, "ready")), None)
    run(8, ((9, "ready"), (9, "passed")), None)
    run(8, ((5, "passed"), (2, "skipped")), (3, 7))
    run(10**12, ((9, "ready"), (9, "ready")), (3, 7))
    run(10**12, ((9, "passed"), (2, "ready")), (8, 10**12))
