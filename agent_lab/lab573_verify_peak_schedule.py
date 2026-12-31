"""LAB-573 不重跑调度和区间优化，能否核验“已经安排了最多分片”？

可信输入 batches 按时刻严格递增，每项为 (毫秒时刻, 正整数名额)。
jobs 每项为 (唯一分片编号, 就绪时刻, 截止时刻)，均为非负整数，
允许就绪与截止相同。单练无需完成前题。按以下优先级返回状态。

1. schedule 须与 jobs 等长。None 表示未安排，其余必须是已有批次
的时刻，满足 就绪时刻 <= 时刻 < 截止时刻。每批不得超额。违反
任一条件返回 "invalid_schedule"，此时无需核对证据。
2. missing 必须恰好包含所有无候选批次的编号。spans 中每个三元组
(lo, hi, gap) 表示从 0 编号的非空批次区间 [lo, hi)，须在界内、
从左到右且不重叠。gap 必须为正，等于有候选且全部候选均在该区间
内的分片数量减去区间名额总和。否则返回 "invalid_proof"。
3. 若未安排数等于 len(missing) 加各 gap 之和，返回 "optimal"，
否则返回 "inconclusive"。不要求特定调度顺序或最短证据。

容器和三元组形状已保证。待核验的数字必须为内置 int，拒绝 bool。
时间 O(m + n log(m+2) + k)，m、n、k 分别为批次、分片和证据条数。
禁止枚举所有分片与区间组合。提示　类比 Go 后端核对资源预订，
用二分定位候选区间，再看首末候选是否归属同一条证据。
复盘　为什么证据不足时，直接声称存在更优计划也可能误导用户？
"""

HOOK = "verify_peak_schedule"


def solve(
    batches: tuple[tuple[int, int], ...], jobs: tuple[tuple[int, int, int], ...],
    schedule: tuple[int | None, ...], missing: frozenset[int],
    spans: tuple[tuple[int, int, int], ...],
) -> str:
    raise NotImplementedError("TODO LAB-573")


def check():
    empty = frozenset()
    assert solve((), (), (), empty, ()) == "optimal"
    slots = ((0, 1), (4, 3), (8, 1))
    jobs = ((1, 0, 1), (2, 0, 1), (3, 8, 9), (4, 8, 9), (5, 0, 9), (0, 1, 4))
    plan = (None, 0, None, 8, 4, None)
    missing = frozenset({0})
    proof = ((0, 1, 1), (2, 3, 1))
    assert solve(slots, jobs, plan, missing, proof) == "optimal"
    assert solve(slots, jobs, plan, missing, proof[:1]) == "inconclusive"
    assert solve(slots, jobs, (None,) * 6, missing, proof) == "inconclusive"
    for bad in (plan[:-1], (0, *plan[1:]), (None, False, *plan[2:]),
                (*plan[:4], 2, None), (*plan[:5], 4), (4, *plan[1:])):
        assert solve(slots, jobs, bad, empty, ()) == "invalid_schedule"
    for absent in (empty, frozenset({False}), frozenset({0, 1}), frozenset({0, 99})):
        assert solve(slots, jobs, plan, absent, proof) == "invalid_proof"
    for bad in (proof[::-1], proof[:1] * 2, ((0, 1, 2),), ((0, 1, True),),
                ((-1, 1, 1),), ((2, 4, 1),), ((1, 1, 1),), ((0, 3, 0),)):
        assert solve(slots, jobs, plan, missing, bad) == "invalid_proof"
    assert solve(((0, 1), (8, 1)), jobs[:4], plan[:4], empty,
                 ((0, 1, 1), (1, 2, 1))) == "optimal"
