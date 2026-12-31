"""LAB-572 能否用多段互不重叠的证据，解释更多分片为何无法按时重试？

batches 按时刻严格递增，每项为 (毫秒时刻, 正整数名额)。jobs 每项
为 (唯一分片编号, 就绪时刻, 截止时刻)。每个分片最多用一个名额，
候选批次满足 就绪时刻 <= 批次时刻 < 截止时刻。时刻和编号均为
非负整数。允许就绪与截止相同。单练无需完成前题。

返回 (无候选分片编号的 frozenset, 证据元组)。无候选者单列。每条
证据为 (lo, hi, 正缺口)，表示从零编号的非空批次区间 [lo, hi)。
缺口等于有候选且全部候选都在此区间的分片数减去区间名额总和。
证据按左端点升序排列，互不重叠。没有正缺口时证据为空元组。

优先最大化缺口总和，再最小化证据条数，最后最小化覆盖批次数。
仍并列时任取一组。批次数 m 至多 2000，分片数 n 至多十万。时间
O(m² + n log(m+2))，额外空间 O(m+n)，禁止逐名额展开。

提示　类比 Go 中按批次维护前缀最优值和前驱。按末个候选批次将
分片分桶，思考移动右端点时怎样更新首候选位置的计数。复盘　若
两处拥挤之间的批次刚好满载，合并证据是否能减少报告篇幅？
"""

HOOK = "pack_peak_deficits"
Batch = tuple[int, int]
Job = tuple[int, int, int]
Witness = tuple[int, int, int]


def solve(
    batches: tuple[Batch, ...], jobs: tuple[Job, ...],
) -> tuple[frozenset[int], tuple[Witness, ...]]:
    raise NotImplementedError("TODO LAB-572")


def check():
    def run(batches, jobs, missing, score):
        absent, spans = solve(batches, jobs)
        assert isinstance(absent, frozenset) and absent == frozenset(missing)
        assert isinstance(spans, tuple)
        choices = [{i for i, (t, _) in enumerate(batches) if a <= t < b} for _, a, b in jobs]
        end = total = width = 0
        for span in spans:
            assert isinstance(span, tuple) and all(type(v) is int for v in span)
            lo, hi, gap = span
            assert end <= lo < hi <= len(batches) and gap > 0
            demand = sum(1 for c in choices if c and c <= set(range(lo, hi)))
            assert gap == demand - sum(cap for _, cap in batches[lo:hi])
            end = hi
            total += gap
            width += hi - lo
        assert (total, len(spans), width) == score

    run((), ((0, 0, 0),), (0,), (0, 0, 0))
    split = ((1, 0, 1), (2, 0, 1), (3, 8, 9), (4, 8, 9))
    slots = ((0, 1), (4, 1), (8, 1))
    run(slots, (), (), (0, 0, 0))
    run(slots, split, (), (2, 2, 2))
    run(slots, split + ((5, 4, 5),), (), (2, 1, 3))
    run(slots, split + ((5, 0, 9), (6, 0, 9)), (), (3, 1, 3))
    run(slots, split[:2] + ((5, 0, 5), (6, 2, 4)), (6,), (1, 1, 1))
    run(((0, 1), (4, 10**30), (8, 1)), split + ((5, 0, 9),), (), (2, 2, 2))
    run(((0, 1), (8, 1)), split, (), (2, 1, 2))
