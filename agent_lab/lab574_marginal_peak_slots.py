"""LAB-574 给哪个批次多一个名额，能多安排一条重试且少改动原计划？

batches 是按时刻严格递增的 (毫秒时刻, 正整数名额) 元组。jobs 每项
为 (唯一分片编号, 就绪时刻, 截止时刻)，均为非负整数。每个分片
最多用一个名额，须满足 就绪时刻 <= 批次时刻 < 截止时刻。schedule
与 jobs 对齐，元素为已安排时刻或 None。保证原计划可行且已安排
最多分片，无需完成前题或重新核验。

逐批独立假设只有该批次增加一个名额。保留所有已安排分片，允许
改变其批次。若能再安排一个原先未安排的分片，求最少需要改变时刻
的原有分片数，新加入者不计。无法增加则填 None。按 batches 顺序
返回元组。仅做离线评估，不修改原计划或实际增加额度。

批次数 m、分片数 n 各可达十万。时间 O((m+n) log(m+2))，空间
O(m+n)。禁止逐批重跑调度或列出全部候选边。提示　从所有未安排
分片同时出发做分层搜索。每个批次可能有多名占用者。类比 Java
TreeSet 的 ceiling 操作，思考如何跳过候选区间内已访问的批次。
复盘　两个批次单独扩容都能多安排一条，能否直接把收益相加？
"""

HOOK = "marginal_peak_slots"


def solve(
    batches: tuple[tuple[int, int], ...], jobs: tuple[tuple[int, int, int], ...],
    schedule: tuple[int | None, ...],
) -> tuple[int | None, ...]:
    raise NotImplementedError("TODO LAB-574")


def check():
    def run(batches, jobs, schedule, expected):
        result = solve(batches, jobs, schedule)
        assert result == expected
        assert all(v is None or type(v) is int for v in result)

    run((), ((0, 0, 1),), (None,), ())
    run(((0, 1),), ((1, 0, 1),), (0,), (None,))
    run(((0, 1), (3, 10**30)), ((1, 0, 1), (2, 1, 3)), (0, None), (None, None))
    slots = ((2, 1), (5, 1), (8, 1), (11, 1))
    jobs = ((0, 2, 3), (1, 2, 6), (2, 5, 9), (3, 8, 9), (4, 11, 12))
    run(slots, jobs, (None, 2, 5, 8, 11), (0, 1, 2, None))
    run(slots, jobs + ((5, 8, 12),), (None, 2, 5, 8, 11, None), (0, 1, 0, 0))
    run(slots, ((1, 2, 12), (2, 2, 6), (3, 5, 9), (4, 8, 12), (5, 2, 3)),
        (2, 5, 8, 11, None), (0, 1, 1, 1))
    run(((0, 2), (4, 1), (9, 1)),
        ((1, 0, 1), (2, 0, 5), (3, 0, 1), (4, 4, 10), (5, 9, 10)),
        (0, 0, None, 4, 9), (0, 1, 2))
    run(((0, 1), (4, 1), (9, 1)),
        ((1, 0, 1), (2, 0, 5), (3, 4, 10), (4, 9, 10)),
        (0, 4, 9, None), (2, 1, 0))
