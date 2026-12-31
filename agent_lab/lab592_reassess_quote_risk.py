"""LAB-592 用户调整费用上限后，旧证据还能支持哪些结论？

报价快照不变。steps 是一次性流，按严格升序列出所有有报价的
非终点步骤。撤回闭区间内全部报价后，最低费用增量为非负整数
或无解。撤回集合相同则结果相同，扩大集合时增量不降，无解
仍无解。空集合增量为 0。增量严格超过上限或无解都算风险。

lookup 是按旧上限 old_cap 核验过的完整极小风险清单索引。
lookup(a,b) 返回 (完整落在 [a,b] 内的记录数, 最强记录)。
没有记录返回 (0, None)，说明该段在旧上限内。否则最强记录
为 (起步, 末步, 该段精确增量)，端点是报价步骤，增量最大的
优先，无解记为 None 且优先级最高。单练自带索引，无需完成前题。

返回函数 assess(lo, hi, new_cap)。针对任意闭区间及新上限，
只用本次证据给出能保证的最强结论。确定无解返回 "impossible"，
确定在上限内返回 "safe"，能确定有风险但无法证明无解返回
"risk"，其余返回 "unknown"。只允许上述单调性推理，不能回查
原始费用或借用其他追问的结果。新旧上限均为非负整数。

0<=lo<=hi，端点可以落在报价间隙。空集合禁止调用索引，否则
只调用一次，传入命中的首末报价步骤。N 个步骤，预处理时间和
空间 O(N)，每次除索引外时间 O(log(N+2))，步骤可达 10**15。

提示　类比 Java 的 NavigableSet.ceiling 和 floor。比较用户
实际撤回的集合与证据覆盖的集合，分别考虑精确值、下界、上界。
复盘　旧清单没有命中时，为什么收紧上限可能需要重新取证？
"""

from collections.abc import Callable, Iterable

HOOK = "reassess_quote_risk"
Risk = tuple[int, int, int | None]


def solve(
    steps: Iterable[int], old_cap: int, lookup: Callable[[int, int], tuple[int, Risk | None]],
) -> Callable[[int, int, int], str]:
    raise NotImplementedError("TODO LAB-592")


def check():
    n = 10**15
    samples = {
        (2, 2): (0, None), (2, 5): (1, (2, 5, 7)),
        (2, 9): (1, (2, 5, 7)), (2, n): (2, (n, n, None)),
    }
    calls = []

    def lookup(a, b):
        calls.append((a, b))
        return samples[a, b]

    assess = solve(iter((2, 5, 9, n)), 4, lookup)
    assert not calls
    assert assess(3, 4, 0) == "safe"
    assert solve(iter(()), 4, lookup)(0, n, 0) == "safe"
    assert not calls
    for lo, hi, cap, expected, key in (
        (0, 3, 4, "safe", (2, 2)), (2, 2, 3, "unknown", (2, 2)),
        (1, 8, 7, "safe", (2, 5)), (2, 5, 6, "risk", (2, 5)),
        (1, 9, 7, "unknown", (2, 9)), (2, 9, 6, "risk", (2, 9)),
        (0, n, n, "impossible", (2, n)), (2, 9, n, "unknown", (2, 9)),
    ):
        assert assess(lo, hi, cap) == expected
        assert calls == [key]
        calls.clear()
