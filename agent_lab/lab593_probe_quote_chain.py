"""LAB-593 逐步扩大撤回范围，只剩几次精确查询，先查哪一段？

ranges 是一次性流，按从小到大给出同一快照上的嵌套闭区间，
端点均为报价步骤，每段严格包含前一段。撤回范围扩大时费用
增量不降，无解仍无解。所有区间使用同一非负上限 cap。

先按输入顺序对每段恰好调用一次 assess(lo, hi, cap)。旧证据
给出的 safe 表示增量不超过上限，risk 表示超过上限或无解，
impossible 表示确定无解，unknown 表示证据不足。已知结论可信。
只判断是否安全，输出时把 impossible 也记作 risk。

先传播已知结论。仍有未知时，最多调用 budget 次内存回调
query(lo, hi)，取得精确增量（非负整数）或无解（None）。
每次选当前未知部分的中位项，偶数时选靠前的一项。每次查询后
立即传播，不能查已确定的区间。全部确定或预算耗尽就停止。
按输入顺序返回由 "safe"、"risk"、"unknown" 组成的元组。
无需完成 LAB-592。预算非负，空流返回 ()。

N 段，除回调外时间和空间 O(N)，精确查询次数不超过 N.bit_length()。
提示　类比 Go 的 sort.Search，先找已证实安全和有风险的边界。
预算耗尽时，保留两条边界之间的不确定性。复盘　为何扩大范围后
仍然安全能证明较小范围安全，而较小范围安全却无法证明反向结论？
"""

from collections.abc import Callable, Iterable

HOOK = "probe_quote_chain"


def solve(
    ranges: Iterable[tuple[int, int]], cap: int, budget: int,
    assess: Callable[[int, int, int], str], query: Callable[[int, int], int | None],
) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-593")


def check():
    spans = ((5, 5), (3, 5), (3, 8), (1, 8), (1, 10), (1, 12))
    values = (1, 3, 7, 8, 11, None)
    s, u, r, x = "safe", "unknown", "risk", "impossible"

    def run(statuses, budget, probes, expected):
        calls = []
        inputs = spans[:len(statuses)]

        def assess(lo, hi, cap):
            assert cap == 7 and inputs[len(calls)] == (lo, hi)
            calls.append((lo, hi))
            return statuses[len(calls) - 1]

        def query(lo, hi):
            assert tuple(calls[:len(inputs)]) == inputs
            calls.append((lo, hi))
            return values[inputs.index((lo, hi))]

        assert solve(iter(inputs), 7, budget, assess, query) == expected
        assert tuple(calls) == inputs + tuple(inputs[i] for i in probes)

    run((), 3, (), ())
    run((u, s, u, u, r, x), 0, (), (s, s, u, u, r, r))
    run((u, u, s, r, u, u), 9, (), (s, s, s, r, r, r))
    run((u,) * 6, 1, (2,), (s, s, s, u, u, u))
    run((u,) * 6, 2, (2, 4), (s, s, s, u, r, r))
    run((u,) * 6, 9, (2, 4, 3), (s, s, s, r, r, r))
    run((s, u, u, u, u, x), 2, (2, 3), (s, s, s, r, r, r))
    run((u,), 1, (0,), (s,))
    assert solve(iter(((1, 12),)), 7, 1, lambda *_: u, lambda *_: None) == (r,)
