"""LAB-575 多个批次同时扩容，怎样多安排重试又尽量保留原时刻？

batches 按时刻严格递增，每项为 (毫秒时刻, 正整数名额)。jobs 每项
为 (唯一分片编号, 就绪时刻, 截止时刻)，均为非负整数。每个分片
最多占一个名额，须满足 就绪时刻 <= 批次时刻 < 截止时刻。schedule
与 jobs 对齐，元素为已安排时刻或 None。原计划可行且已安排最多
分片。extra 与 batches 对齐，表示本轮同时新增的非负名额数。

返回与 jobs 对齐的新计划元组。原已安排分片必须仍有名额。优先
最大化新安排的分片数，其次最小化改变时刻的原有分片数。只看最终
时刻，新加入者不算换位。仍并列时任取一份。只规划，不实际扩容。
单练无需完成前题。

批次和分片各不超过 100，名额可达 10**15。不得展开名额或枚举
全部计划。提示　类比 Go 后端的资源分配，考虑最小费用最大流。
从原计划开始增广时，如何表示移动一名原占用者的代价？如果后续
路径要撤销这次移动，又应怎样修正费用？
复盘　两个新增名额都依赖同一名原占用者让位时，会发生什么？
"""

HOOK = "joint_peak_slots"
Plan = tuple[int | None, ...]


def solve(
    batches: tuple[tuple[int, int], ...], jobs: tuple[tuple[int, int, int], ...],
    schedule: Plan, extra: tuple[int, ...],
) -> Plan:
    raise NotImplementedError("TODO LAB-575")


def check():
    def run(slots, jobs, old, extra, expected):
        plan = solve(slots, jobs, old, extra)
        assert isinstance(plan, tuple) and len(plan) == len(jobs)
        free = {t: cap + delta for (t, cap), delta in zip(slots, extra, strict=True)}
        added = moved = 0
        for (_, ready, deadline), before, after in zip(jobs, old, plan, strict=True):
            if after is None:
                assert before is None
                continue
            assert type(after) is int and after in free and ready <= after < deadline
            free[after] -= 1
            assert free[after] >= 0
            added += before is None
            moved += before is not None and before != after
        assert (added, moved) == expected

    run((), ((0, 0, 0),), (None,), (), (0, 0))
    slots = ((0, 1), (4, 1), (8, 1))
    jobs = ((1, 0, 9), (2, 4, 5), (3, 8, 9), (4, 0, 1), (5, 0, 1))
    old = (0, 4, 8, None, None)
    run(slots, jobs, old, (0, 0, 0), (0, 0))
    run(slots, jobs, old, (0, 1, 1), (1, 1))
    run(slots, jobs, old, (1, 1, 1), (2, 1))
    run(slots, jobs, old, (10**15, 0, 0), (2, 0))
    run(((0, 2), (4, 1), (8, 1)), jobs + ((6, 0, 5),), old + (0,), (0, 1, 1), (2, 2))
    chain = ((1, 0, 5), (2, 4, 9), (3, 8, 9), (4, 0, 1))
    run(slots, chain, old[:4], (0, 0, 1), (1, 2))
    run(slots, chain, old[:4], (0, 1, 1), (1, 1))
    run(slots, chain + ((5, 4, 9),), old, (0, 0, 1), (1, 0))
