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


CASES = {"metrics-missing-demo": (), "metrics-missing-edge": (375,),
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


def play(policy, case):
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
