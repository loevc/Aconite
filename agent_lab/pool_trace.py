"""只读连接池观测样本。应用进程内的单调时钟，单位为毫秒。"""

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class QueryCall:
    call_id: str
    start: int
    end: int


@dataclass(frozen=True)
class Checkout:
    request_id: str
    requested: int
    acquired: int | None
    finished: int
    calls: tuple[QueryCall, ...] = ()


@dataclass(frozen=True)
class PoolTiming:
    wait_ms: int
    held_ms: int
    query_ms: int
    outside_query_ms: int


CASES = {"pool-time-demo": (), "pool-time-replay": (381,), "pool-time-invalid": (381,)}


def read_checkout():
    first = QueryCall("q1", 810, 830)
    second = QueryCall("q2", 930, 960)
    return Checkout("req-7", 0, 800, 1000, (second, first, second))


def play(policy, case):
    sample = read_checkout()
    if case == "pool-time-demo":
        lines = ["req-7 在 0 ms 申请连接，800 ms 拿到，1000 ms 归还。"]
        for call in sample.calls:
            lines.append(f"{call.call_id} 调用区间 [{call.start}, {call.end}) ms")
        return (*lines, "模型说数据库执行 SQL 花了整整一秒。哪些时间能从这些记录中确认？")
    measure = policy.measure_checkout
    if measure is None:
        raise ValueError("需要 LAB-381")
    if case == "pool-time-invalid":
        overlap = QueryCall("q3", 825, 840)
        try:
            measure(replace(sample, calls=(*sample.calls, overlap)))
        except ValueError:
            return ("q1 和 q3 在串行连接上重叠，暂停使用这条轨迹。",)
        raise ValueError("不同调用编号的重叠区间不能当作重复上报")
    timing = measure(sample)
    if timing != PoolTiming(800, 200, 50, 150):
        raise ValueError("检查重复上报以及查询与持有时间的包含关系")
    timeout = measure(Checkout("req-8", 30, None, 530))
    if timeout != PoolTiming(500, 0, 0, 0):
        raise ValueError("申请超时的请求没有持有连接")
    return (f"req-7 等待 {timing.wait_ms} ms，持有 {timing.held_ms} ms。"
            f"持有期间查询调用占 {timing.query_ms} ms，其他时间占 {timing.outside_query_ms} ms。",
            f"req-8 等待 {timeout.wait_ms} ms 后超时，未拿到连接。")
