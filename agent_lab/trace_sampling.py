"""订单服务离线样本。一次调用可能被采集器重复投递。"""

from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class SampledCall:
    trace_id: str
    slow: bool
    inclusion: Fraction


CASES = {"sampling-demo": (), "sampling-tail": (405,), "sampling-replay": (405,)}


def order_samples():
    return (SampledCall("s1", True, Fraction(1)),
            SampledCall("s2", True, Fraction(1)),
            SampledCall("f1", False, Fraction(1, 8)))


def play(policy, case):
    rows = order_samples()
    if case == "sampling-demo":
        return ("订单服务保留全部慢请求，每个普通请求以 1/8 的概率入样。",
                "日志中有两个慢请求和一个普通请求。能直接说约 67% 的订单请求很慢吗？")
    estimate = policy.estimate_slow_share
    if estimate is None:
        raise ValueError("需要 LAB-405")
    if case == "sampling-replay":
        rows = (*rows, rows[0], rows[0])
    result = estimate(rows)
    if not isinstance(result, Fraction) or result != Fraction(1, 5):
        raise ValueError("请检查请求去重、入样概率与加权分母")
    return (f"收到 {len(rows)} 条记录，去重后样本慢请求占比为 2/3。",
            f"按入样概率校正后估计为 {result}。样本很小，不能当作全量实测值。")
