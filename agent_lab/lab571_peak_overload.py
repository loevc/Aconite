"""LAB-571 总名额看似充足，怎样指出无法靠调整顺序消除的局部缺口？

batches 按时刻严格递增，每项为 (毫秒时刻, 正整数名额)。jobs 每项
为 (唯一分片编号, 就绪时刻, 截止时刻)。每个分片最多用一个名额，
候选批次满足 就绪时刻 <= 批次时刻 < 截止时刻。时间及编号均为
非负整数，允许就绪与截止相同。无需完成 LAB-570。

返回 (无候选分片编号的 frozenset, 最强单区间证据)。无候选者单列，
不参与区间统计。对连续非空批次区间 [lo, hi)，只统计全部候选批次
都落在其中的分片。缺口为这个数量减去区间名额总和。仅考虑正缺口，
优先选缺口最大、其次批次数最少、最后 lo 最小的区间。证据为
(lo, hi, 缺口)，边界使用从 0 开始的批次下标。没有正缺口返回 None。

批次数 m、分片数 n 各可达十万。时间 O((m+n) log(m+2))，空间
O(m+n)。禁止枚举区间或展开名额。提示　用二分定位每个分片的
首末候选。固定右边界向右扫描时，新计入的分片会改变哪些左端点
的得分？可参考 Java 中支持区间加和最大值查询的线段树。
复盘　两个互不相交的拥挤区间之间若有大量空位，单个区间的最大
缺口能否直接当成所有未安排分片的数量？
"""

HOOK = "peak_overload"
Batch = tuple[int, int]
Job = tuple[int, int, int]


def solve(
    batches: tuple[Batch, ...], jobs: tuple[Job, ...],
) -> tuple[frozenset[int], tuple[int, int, int] | None]:
    raise NotImplementedError("TODO LAB-571")


def check():
    def run(batches, jobs, missing, witness):
        result = solve(batches, jobs)
        assert result == (frozenset(missing), witness)
        assert isinstance(result[0], frozenset)

    run((), (), (), None)
    run((), ((7, 0, 1),), (7,), None)
    slots = ((2, 1), (5, 1), (8, 5))
    run(slots, ((1, 0, 2), (9, 3, 5), (2, 5, 5), (3, 5, 8), (8, 9, 10)),
        (1, 9, 2, 8), None)
    crowded = ((3, 2, 6), (1, 1, 6), (4, 2, 3), (2, 2, 8))
    run(slots, crowded + ((0, 3, 4),), (0,), (0, 2, 2))
    run(slots, ((9, 0, 6), (8, 2, 9), (7, 2, 9)), (), None)
    run(slots, ((7, 2, 3), (3, 2, 3), (1, 2, 6)), (), (0, 1, 1))
    run(slots, ((7, 5, 6), (3, 5, 6), (1, 2, 6)), (), (1, 2, 1))
    split = ((1, 0, 1), (2, 0, 1), (3, 8, 9), (4, 8, 9))
    run(((0, 1), (4, 10**30), (8, 1)), split, (), (0, 1, 1))
    run(((0, 1), (8, 1)), split, (), (0, 2, 2))
