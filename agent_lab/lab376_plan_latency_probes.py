"""LAB-376 查询额度有限，怎样让全库达标次数的范围尽可能窄？

windows、limit_us 已通过 LAB-375 验证，bounds 为同一输入的可信结果。
costs 只给出可查分片的价格，未报价不能查，额外来源忽略。预算 budget
为非负整数。清单内所有已报价的价格须为正整数。均排除 bool，违规抛
ValueError。先校验，即使预算为零或结论已确定也要校验。

仅在 verdict 为 unknown 时制定计划，否则返回 ProbePlan()。一次只查一个
分片在阈值处的精确累计次数。假设查询均成功，每个来源最多一次。
收益是该分片原先的最大达标次数减最小达标次数。缺报时考虑全部查询，
已有直方图时只有跨过阈值的区间可能贡献收益。各分片独立，收益可相加。

预算内最大化总收益，平局优先总价低，再优先调用次数少，最后选原清单
下标元组字典序最小的组合。按清单原序返回 ProbePlan(sources, cost,
reduction)，没有收益时返回空计划。不调用工具，不修改输入。

提示：类比 Java 服务的 0/1 背包问题。预算最多 2000 点，分片最多 100 个，
避免枚举所有子集。复盘：最大化范围缩小量是否保证本轮能判断 P95 达标？
"""

from dataclasses import replace

from .latency_metrics import LatencyBand, ProbePlan, ShardWindow, TargetBounds

HOOK = "plan_latency_probes"


def solve(windows: tuple[ShardWindow, ...], bounds: TargetBounds, limit_us: int,
          costs: dict[str, int], budget: int) -> ProbePlan:
    raise NotImplementedError("TODO LAB-376")


def check():
    missing = (ShardWindow("x", 9), ShardWindow("y", 6), ShardWindow("w", 6))
    initial = TargetBounds("unknown", 20, 0, 21, ("x", "y", "w"))
    assert solve(missing, initial, 15, {"x": 4, "y": 3, "w": 3}, 6) == ProbePlan(("y", "w"), 6, 12)
    a = ShardWindow("z", 20, (LatencyBand(10, 8), LatencyBand(20, 6), LatencyBand(None, 6)))
    b, c = ShardWindow("b", 3), ShardWindow("a", 3)
    rows = (a, b, c)
    bounds = TargetBounds("unknown", 13, 8, 20, ("z", "b", "a"))
    costs = {"a": 2, "b": 2, "z": 4, "foreign": 0}
    assert solve(rows, bounds, 15, costs, 4) == ProbePlan(("z",), 4, 6)
    assert solve(rows, bounds, 15, costs, 6) == ProbePlan(("z", "b"), 6, 9)
    assert solve(rows, bounds, 15, {**costs, "z": 5}, 5) == ProbePlan(("b", "a"), 4, 6)
    assert solve(rows, bounds, 15, {"z": 1}, 3) == ProbePlan(("z",), 1, 6)
    assert solve(rows, bounds, 15, costs, 0) == ProbePlan()
    assert solve(rows, bounds, 15, {}, 8) == ProbePlan()
    edge = TargetBounds("unknown", 13, 8, 14, ("b", "a"))
    assert solve(rows, edge, 10, costs, 4) == ProbePlan(("b", "a"), 4, 6)
    tail = TargetBounds("unknown", 18, 14, 26, bounds.uncertain)
    assert solve(rows, tail, 21, costs, 8) == ProbePlan(bounds.uncertain, 8, 12)
    for verdict, rank in (("met", 8), ("breach", 21)):
        known = replace(bounds, verdict=verdict, rank=rank)
        assert solve(rows, known, 15, costs, 8) == ProbePlan()
    empty = TargetBounds("no_data", None, 0, 0)
    assert solve((), empty, 15, {}, 8) == ProbePlan()
    many = tuple(ShardWindow(str(i), 1) for i in range(60))
    names = tuple(row.source for row in many)
    wide = TargetBounds("unknown", 57, 0, 60, names)
    assert solve(many, wide, 0, dict.fromkeys(names, 1), 30) == ProbePlan(names[:30], 30, 30)
    for prices, cap in (({"z": 0}, 0), ({"a": True}, 2), ({"b": 1.0}, 3),
                        (costs, True), (costs, -1), (costs, 1.5)):
        try:
            solve(rows, known, 15, prices, cap)
        except ValueError:
            continue
        raise AssertionError("先校验预算和清单内的报价")
