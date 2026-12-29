"""数据库诊断 Agent 的离线延迟工具。每次返回一个采样窗口的累计桶。"""

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Bucket:
    upper: int | None
    unit: str
    cumulative: int


@dataclass(frozen=True)
class LatencySample:
    source: str
    total: int
    buckets: tuple[Bucket, ...]


@dataclass(frozen=True)
class LatencyBand:
    upper_us: int | None
    count: int


@dataclass(frozen=True)
class PercentileRange:
    rank: int
    above_us: int | None
    through_us: int | None


@dataclass(frozen=True)
class ThresholdCount:
    source: str
    limit_us: int
    count: int


@dataclass(frozen=True)
class ShardHistogram:
    source: str
    bands: tuple[LatencyBand, ...]


@dataclass(frozen=True)
class ShardWindow:
    source: str
    total: int
    bands: tuple[LatencyBand, ...] | None = None


@dataclass(frozen=True)
class TargetBounds:
    verdict: str
    rank: int | None
    minimum: int
    maximum: int
    uncertain: tuple[str, ...] = ()


@dataclass(frozen=True)
class ProbePlan:
    sources: tuple[str, ...] = ()
    cost: int = 0
    reduction: int = 0


@dataclass(frozen=True)
class ProbeOutcome:
    windows: tuple[ShardWindow, ...]
    spent: int
    timeouts: tuple[str, ...] = ()
    rejected: tuple[str, ...] = ()


@dataclass(frozen=True)
class LatencyClaim:
    basis_points: int
    limit_us: int
    total: int
    verdict: str
    minimum: int
    maximum: int
    spent: int
    evidence: tuple[tuple[str, str], ...]


CASES = {"metrics-report-demo": (), "metrics-report-loop": (380,),
         "metrics-report-flow": tuple(range(371, 381)),
         "metrics-audit-demo": (), "metrics-audit-overclaim": (379,),
         "metrics-audit-flow": (375, 379),
         "metrics-run-demo": (), "metrics-run-timeout": (378,),
         "metrics-run-flow": (375, 376, 377, 378),
         "metrics-refine-demo": (), "metrics-refine-conflict": (377,),
         "metrics-refine-flow": (375, 376, 377),
         "metrics-plan-demo": (), "metrics-plan-budget": (376,),
         "metrics-plan-flow": (375, 376),
         "metrics-missing-demo": (), "metrics-missing-edge": (375,),
         "metrics-missing-flow": (371, 375),
         "metrics-shard-demo": (), "metrics-shard-replay": (374,),
         "metrics-shard-flow": (371, 372, 374),
         "metrics-target-demo": (), "metrics-target-stale": (373,),
         "metrics-target-flow": (371, 372, 373),
         "metrics-bucket-demo": (), "metrics-bucket-mixed": (371,),
         "metrics-bucket-conflict": (371,), "metrics-rank-demo": (),
         "metrics-rank-tail": (372,), "metrics-rank-flow": (371, 372)}


def read_latency(conflict: bool = False) -> LatencySample:
    rows = (Bucket(1, "s", 99), Bucket(100, "ms", 80), Bucket(None, "us", 100),
            Bucket(500_000, "us", 96), Bucket(500, "ms", 96))
    if conflict:
        rows = (*rows[:-1], replace(rows[-1], cumulative=97))
    return LatencySample("db-primary/window-7", 100, rows)


def rank_scene(policy, case):
    if case == "metrics-rank-demo":
        return ("两组各 100 次查询，均有 80 次耗时 90 ms，3 次耗时 900 ms，1 次耗时 2 s。",
                "其余 16 次在甲组均为 110 ms，在乙组均为 490 ms。",
                "只看 100、500、1000 ms 和无穷四个累计桶，能分辨两组的 P95 吗？")
    if policy.locate_percentile is None:
        raise ValueError("需要 LAB-372")
    if case == "metrics-rank-tail":
        bands = (LatencyBand(100_000, 98), LatencyBand(500_000, 0), LatencyBand(None, 2))
        result = policy.locate_percentile(bands, 9900)
        if result != PercentileRange(99, 500_000, None):
            raise ValueError("空桶仍提供边界，尾桶没有有限上界")
        return ("第 99 次（按耗时升序）超过 500 ms，无法确定 P99 的上界。",)
    if policy.normalize_latency is None:
        raise ValueError("需要 LAB-371")
    sample = read_latency()
    bands = policy.normalize_latency(sample)
    if policy.locate_percentile(bands, 9500) != PercentileRange(95, 100_000, 500_000):
        raise ValueError("请核对第 95 个观测的上下界")
    if policy.locate_percentile(bands, 9600) != PercentileRange(96, 100_000, 500_000):
        raise ValueError("累计次数等于目标名次时仍在当前桶内")
    return (f"{sample.source} 的 P95 和 P96 均在 (100 ms, 500 ms]。",
            "这份直方图不能证明两个百分位耗时相等。")


def target_scene(policy, case):
    if case == "metrics-target-demo":
        return ("100 次查询中，80 次不超过 100 ms，96 次不超过 500 ms。目标是 P95 ≤ 300 ms。",
                "只允许补查一个累计计数。查哪个边界？返回 94 和 95 时，结论有何不同？")
    check = policy.check_latency_target
    if check is None:
        raise ValueError("需要 LAB-373")
    sample = read_latency()
    stale = case == "metrics-target-stale"
    if stale:
        bands = (LatencyBand(100_000, 80), LatencyBand(500_000, 16),
                 LatencyBand(1_000_000, 3), LatencyBand(None, 1))
        interval = PercentileRange(95, 100_000, 500_000)
    else:
        if policy.normalize_latency is None or policy.locate_percentile is None:
            raise ValueError("需要 LAB-371 和 372")
        bands = policy.normalize_latency(sample)
        interval = policy.locate_percentile(bands, 9500)
        if interval != PercentileRange(95, 100_000, 500_000):
            raise ValueError("先核对 P95 所在区间")
    calls = []

    def probe(source, limit_us):
        calls.append((source, limit_us))
        if stale:
            return ThresholdCount("db-primary/window-8", 300_000, 95)
        return ThresholdCount(sample.source, 300_000, 94)

    if not stale:
        for limit, expected in ((100_000, "breach"), (500_000, "met")):
            if check(sample.source, bands, interval, limit, probe) != expected or calls:
                raise ValueError("区间边界已足够裁决，不应消耗查询")
    verdict = check(sample.source, bands, interval, 300_000, probe)
    if calls != [(sample.source, 300_000)]:
        raise ValueError("只应补查一次原窗口的 300 ms 累计计数")
    if stale:
        if verdict != "review":
            raise ValueError("不能用下一窗口的数据确认本次达标")
        return ("工具返回 window-8，无法用它判断 window-7 是否达标。",)
    if verdict != "breach":
        raise ValueError("只有 94 次不超过 300 ms，请重查目标名次")
    return (f"{sample.source} 补查一次，100 次中有 94 次不超过 300 ms。",
            "P95 超过 300 ms，具体耗时仍未知。")


def shard_scene(policy, case):
    if case == "metrics-shard-demo":
        return ("同一窗口内，甲分片有 96 次查询，每次 80 ms。乙分片有 4 次，每次 900 ms。",
                "模型把两个 P95 平均得到 490 ms。若按全部查询排序，第 95 次在哪里？")
    if policy.merge_latency_shards is None:
        raise ValueError("需要 LAB-374")
    a = LatencySample("a/w7", 96, (Bucket(100, "ms", 96), Bucket(500, "ms", 96),
                                   Bucket(None, "us", 96)))
    b = LatencySample("b/w7", 4, (Bucket(100_000, "us", 0), Bucket(1, "s", 4),
                                 Bucket(None, "us", 4)))
    flow = case == "metrics-shard-flow"
    if flow:
        if policy.normalize_latency is None or policy.locate_percentile is None:
            raise ValueError("需要 LAB-371 和 372")
        left = ShardHistogram(a.source, policy.normalize_latency(a))
        right = ShardHistogram(b.source, policy.normalize_latency(b))
    else:
        left = ShardHistogram(a.source, (LatencyBand(100_000, 96), LatencyBand(500_000, 0),
                                         LatencyBand(None, 0)))
        right = ShardHistogram(b.source, (LatencyBand(100_000, 0), LatencyBand(1_000_000, 4),
                                          LatencyBand(None, 0)))
    merged = policy.merge_latency_shards((a.source, b.source), (right, left, right))
    if merged != (LatencyBand(100_000, 96), LatencyBand(None, 4)):
        raise ValueError("检查公共边界及乙分片的重复回调")
    lines = ("乙分片重复返回。去重后共 100 次，其中 96 次不超过 100 ms。",)
    if not flow:
        return lines
    if policy.locate_percentile(merged, 9500) != PercentileRange(95, None, 100_000):
        raise ValueError("应按全库查询总数确定名次")
    return (*lines, "a/w7 与 b/w7 合并后，P95 在 [0, 100 ms] 内。")


def missing_scene(policy, case):
    if case == "metrics-missing-demo":
        return ("全库共 100 次查询。甲分片有 96 次，其中 94 次不超过 300 ms。乙的 4 次缺少延迟数据。",
                "若目标是 P95 ≤ 300 ms，乙至少有几次不超过阈值才能达标？若甲已有 95 次呢？")
    assess = policy.bound_latency_target
    if assess is None:
        raise ValueError("需要 LAB-375")
    missing = ShardWindow("b/w7", 4)
    if case == "metrics-missing-edge":
        for count, verdict in ((94, "unknown"), (95, "met"), (90, "breach")):
            a = ShardWindow("a/w7", 96, (LatencyBand(300_000, count), LatencyBand(None, 96 - count)))
            result = assess((a, missing), 9500, 300_000)
            if result != TargetBounds(verdict, 95, count, count + 4, ("b/w7",)):
                raise ValueError("即使乙的四次全都达标，也要检查能否达到第 95 名")
        return ("甲有 94 次时仍需补查，95 次时已达标，90 次时必超标。",)
    if policy.normalize_latency is None:
        raise ValueError("需要 LAB-371")
    sample = LatencySample("a/w7", 96, (Bucket(500, "ms", 96), Bucket(100, "ms", 94),
                                        Bucket(None, "us", 96)))
    a = ShardWindow(sample.source, sample.total, policy.normalize_latency(sample))
    before = assess((a, missing), 9500, 300_000)
    if before != TargetBounds("unknown", 95, 94, 100, ("a/w7", "b/w7")):
        raise ValueError("别漏掉甲分片跨越阈值的区间")
    late = LatencySample("b/w7", 4, (Bucket(300_000, "us", 1), Bucket(None, "us", 4)))
    b = ShardWindow(late.source, late.total, policy.normalize_latency(late))
    after = assess((a, b), 9500, 300_000)
    if after != TargetBounds("met", 95, 95, 97, ("a/w7",)):
        raise ValueError("乙已确认一次，甲的两次仍不确定")
    return ("乙缺报时，不超过 300 ms 的有 94 至 100 次。",
            "乙返回后范围缩至 95 至 97 次，已能确认 P95 达标。")


def probe_plan_scene(policy, case):
    if case == "metrics-plan-demo":
        return ("有 6 点预算，查甲花 4 点可消除 9 次查询的不确定性，查乙、丙各花 3 点各消除 6 次。",
                "若先选每点收益最高的分片，还能让达标次数的范围缩到最小吗？")
    if policy.plan_latency_probes is None:
        raise ValueError("需要 LAB-376")
    a = ShardWindow("a", 88, (LatencyBand(100_000, 79), LatencyBand(500_000, 9), LatencyBand(None, 0)))
    b, c = ShardWindow("b", 6), ShardWindow("c", 6)
    rows = (a, b, c)
    expected = TargetBounds("unknown", 95, 79, 100, ("a", "b", "c"))
    flow = case == "metrics-plan-flow"
    if flow and policy.bound_latency_target is None:
        raise ValueError("需要 LAB-375")
    bounds = policy.bound_latency_target(rows, 9500, 300_000) if flow else expected
    if bounds != expected:
        raise ValueError("请核对跨界桶和两份缺报的总量")
    costs = {"a": 4, "b": 3, "c": 3}
    plan = policy.plan_latency_probes(rows, bounds, 300_000, costs, 6)
    if plan != ProbePlan(("b", "c"), 6, 12):
        raise ValueError("比较查甲与同时查乙、丙能消除的区间宽度")
    lines = ("6 点预算选乙、丙。若都返回，计数范围的宽度从 21 降到 9。",)
    if not flow:
        return lines
    replies = {"b": 6, "c": 0}
    updated = tuple(replace(row, bands=(LatencyBand(300_000, replies[row.source]),
                                        LatencyBand(None, row.total - replies[row.source])))
                    if row.source in plan.sources else row for row in rows)
    after = policy.bound_latency_target(updated, 9500, 300_000)
    if after != TargetBounds("breach", 95, 85, 94, ("a",)):
        raise ValueError("乙全部达标、丙全部超标时，最多 94 次达标")
    if policy.plan_latency_probes(updated, after, 300_000, costs, 4) != ProbePlan():
        raise ValueError("下一轮即使有新预算，也不应继续补查已确定的结论")
    return (*lines, "乙有 6 次达标，丙有 0 次。全库最多 94 次达标，停止补查。")


def refine_scene(policy, case):
    if case == "metrics-refine-demo":
        return ("甲有 96 次查询，89 次不超过 100 ms，96 次不超过 500 ms。",
                "补查得到 300 ms 以内有 95 次。如何保留原来的两个边界？",
                "如果随后又收到 400 ms 以内只有 94 次的回执，能一起采用吗？")
    refine = policy.refine_latency_window
    if refine is None:
        raise ValueError("需要 LAB-377")
    a = ShardWindow("a/w7", 96, (LatencyBand(100_000, 89), LatencyBand(500_000, 7),
                                   LatencyBand(None, 0)))
    reply = ThresholdCount(a.source, 300_000, 95)
    if case == "metrics-refine-conflict":
        try:
            refine(a, (reply, ThresholdCount(a.source, 400_000, 94)))
        except ValueError:
            return ("两份回执单独看都在旧桶允许的范围内，合在一起却违反累计计数的单调性。",)
        raise ValueError("不能接受随阈值增大而减少的累计次数")
    assess, plan = policy.bound_latency_target, policy.plan_latency_probes
    if assess is None or plan is None:
        raise ValueError("需要 LAB-375 和 376")
    b = ShardWindow("b/w7", 4)
    before = assess((a, b), 9500, 300_000)
    if before != TargetBounds("unknown", 95, 89, 100, (a.source, b.source)):
        raise ValueError("补查前应保留甲的跨界桶和乙的缺报")
    chosen = plan((a, b), before, 300_000, {a.source: 4, b.source: 3}, 4)
    if chosen != ProbePlan((a.source,), 4, 7):
        raise ValueError("本轮只够查询一个分片，甲能缩小更多")
    updated = refine(a, (reply, reply))
    if updated != replace(a, bands=(a.bands[0], LatencyBand(300_000, 6),
                                    LatencyBand(500_000, 1), a.bands[-1])):
        raise ValueError("重复响应只用一次，保留 100 ms 和 500 ms 两个边界")
    after = assess((updated, b), 9500, 300_000)
    if after != TargetBounds("met", 95, 95, 99, (b.source,)):
        raise ValueError("更新后仍需纳入乙的四次查询")
    return ("甲的补查结果重复到达。全库有 95 至 99 次不超过 300 ms，P95 达标。",
            "追问甲分片时，仍能确认 (300 ms, 500 ms] 内有 1 次查询。")


def probe_run_scene(policy, case):
    if case == "metrics-run-demo":
        return ("甲的 90 次查询都在 300 ms 以内。乙有 4 次，补查花 2 点后超时。",
                "丙有 6 次，补查花 3 点，确认其中 5 次在 300 ms 以内。",
                "全库 P95 能否确认达标？这轮预算要扣几点？")
    execute = policy.execute_latency_plan
    if execute is None:
        raise ValueError("需要 LAB-378")
    flow = case == "metrics-run-flow"
    if flow and any(p is None for p in (policy.bound_latency_target, policy.plan_latency_probes,
                                        policy.refine_latency_window)):
        raise ValueError("需要 LAB-375 至 377")
    a = ShardWindow("a", 90, (LatencyBand(300_000, 90), LatencyBand(None, 0)))
    b, c = ShardWindow("b", 4), ShardWindow("c", 6)
    rows = (a, b, c)
    costs = {"b": 2, "c": 3}
    plan = ProbePlan(("b", "c"), 5, 10)
    if flow:
        bounds = policy.bound_latency_target(rows, 9500, 300_000)
        if bounds != TargetBounds("unknown", 95, 90, 100, ("b", "c")):
            raise ValueError("补查前仍有十次查询待确认")
        selected = policy.plan_latency_probes(rows, bounds, 300_000, costs, 5)
        if selected != plan:
            raise ValueError("预算足够查询乙和丙")
        plan = selected
    calls = []
    reply = ThresholdCount("c", 300_000, 5)
    updated = replace(c, bands=(LatencyBand(300_000, 5), LatencyBand(None, 1)))

    def probe(source, limit):
        calls.append((source, limit))
        if source == "b":
            raise TimeoutError("乙超时")
        return reply

    def merge(window, replies):
        if window != c or replies != (reply,):
            raise ValueError("只应合并丙的回执")
        return updated

    refine = policy.refine_latency_window if flow else merge
    result = execute(rows, plan, 300_000, costs, 5, probe, refine)
    if calls != [("b", 300_000), ("c", 300_000)]:
        raise ValueError("每个分片只查一次，乙超时后仍需查询丙")
    if result != ProbeOutcome((a, b, updated), 5, ("b",)):
        raise ValueError("超时也计费，保留乙的缺报状态和丙的证据")
    lines = ("乙超时，丙返回有效计数。本轮共花 5 点。",)
    if not flow:
        return lines
    after = policy.bound_latency_target(result.windows, 9500, 300_000)
    if after != TargetBounds("met", 95, 95, 99, ("b",)):
        raise ValueError("乙的四次仍未知，但已有 95 次达标")
    return (*lines, "全库有 95 至 99 次不超过 300 ms，P95 达标。")


def audit_scene(policy, case):
    if case == "metrics-audit-demo":
        return ("工具记录显示甲有 90 次达标，乙的 4 次超时未查明，丙有 5 次达标、1 次超标。",
                "模型草稿写道“P95 达标，恰好 95 次在 300 ms 内，所有分片均已核实”。",
                "哪部分可以保留？哪些陈述超出了证据？")
    audit = policy.audit_latency_claim
    if audit is None:
        raise ValueError("需要 LAB-379")
    a = ShardWindow("a", 90, (LatencyBand(300_000, 90), LatencyBand(None, 0)))
    b = ShardWindow("b", 4)
    c = ShardWindow("c", 6, (LatencyBand(300_000, 5), LatencyBand(None, 1)))
    outcome = ProbeOutcome((a, b, c), 5, ("b",))
    bounds = TargetBounds("met", 95, 95, 99, ("b",))
    if case == "metrics-audit-flow":
        if policy.bound_latency_target is None:
            raise ValueError("需要 LAB-375")
        computed = policy.bound_latency_target(outcome.windows, 9500, 300_000)
        if computed != bounds:
            raise ValueError("先核对全库达标范围")
        bounds = computed
    draft = LatencyClaim(9500, 300_000, 100, "met", 95, 95, 5,
                         (("c", "exact"), ("a", "exact"), ("b", "exact")))
    if audit(outcome, bounds, 9500, 300_000, draft) != ("range", "evidence"):
        raise ValueError("结论正确也要指出虚假的精确次数和遗漏的超时")
    revised = replace(draft, maximum=99, evidence=(*draft.evidence[:2], ("b", "timeout")))
    if audit(outcome, bounds, 9500, 300_000, revised) != ():
        raise ValueError("修订稿已保留不确定性，引用顺序可以不同")
    return ("草稿退回修订。乙补查超时，不能声称所有分片已核实。",
            "修订稿通过。100 次中有 95 至 99 次不超过 300 ms，P95 达标。")


def play(policy, case):
    if case.startswith("metrics-report-"):
        from .latency_report import report_scene
        return report_scene(policy, case)
    if case.startswith("metrics-audit-"):
        return audit_scene(policy, case)
    if case.startswith("metrics-run-"):
        return probe_run_scene(policy, case)
    if case.startswith("metrics-refine-"):
        return refine_scene(policy, case)
    if case.startswith("metrics-plan-"):
        return probe_plan_scene(policy, case)
    if case.startswith("metrics-missing-"):
        return missing_scene(policy, case)
    if case.startswith("metrics-shard-"):
        return shard_scene(policy, case)
    if case.startswith("metrics-target-"):
        return target_scene(policy, case)
    if case.startswith("metrics-rank-"):
        return rank_scene(policy, case)
    sample = read_latency(case == "metrics-bucket-conflict")
    if case == "metrics-bucket-demo":
        lines = [f"{sample.source} 共 {sample.total} 次查询。每行是累计次数。"]
        for row in sample.buckets:
            label = "全部" if row.upper is None else f"≤ {row.upper} {row.unit}"
            lines.append(f"{label}  {row.cumulative} 次")
        return (*lines, "模型说有 96 次查询落在 (100 ms, 500 ms]。你会接受这句话吗？")
    if policy.normalize_latency is None:
        raise ValueError("需要 LAB-371")
    if case == "metrics-bucket-conflict":
        try:
            policy.normalize_latency(sample)
        except ValueError:
            return ("同一上界对应两个累计值，暂停引用本窗口。",)
        raise ValueError("必须拒绝单位换算后互相冲突的桶")
    bands = policy.normalize_latency(sample)
    expected = (LatencyBand(100_000, 80), LatencyBand(500_000, 16),
                LatencyBand(1_000_000, 3), LatencyBand(None, 1))
    if bands != expected:
        raise ValueError("检查单位、重复边界和相邻累计值之差")
    return (f"{sample.source} 的 (100 ms, 500 ms] 内有 {bands[1].count} 次查询。",
            f"超过 1 秒的有 {bands[-1].count} 次，具体耗时未知。")
