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


CASES = {"metrics-bucket-demo": (), "metrics-bucket-mixed": (371,),
         "metrics-bucket-conflict": (371,)}


def read_latency(conflict: bool = False) -> LatencySample:
    rows = (Bucket(1, "s", 99), Bucket(100, "ms", 80), Bucket(None, "us", 100),
            Bucket(500_000, "us", 96), Bucket(500, "ms", 96))
    if conflict:
        rows = (*rows[:-1], replace(rows[-1], cumulative=97))
    return LatencySample("db-primary/window-7", 100, rows)


def play(policy, case):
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
