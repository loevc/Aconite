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


CASES = {"metrics-bucket-demo": (), "metrics-bucket-mixed": (371,),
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


def play(policy, case):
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
