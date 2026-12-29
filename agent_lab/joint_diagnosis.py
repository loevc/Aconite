"""联合工单。数据库采样窗口和连接池回放来自两个只读工具。"""

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class ObservationWindow:
    service: str
    clock: str
    start: int
    end: int
    offset_min: int
    offset_max: int


@dataclass(frozen=True)
class Overlap:
    minimum_ms: int
    maximum_ms: int


CASES = {"joint-time-demo": (), "joint-time-shared": (391,), "joint-time-independent": (391,)}


def read_windows():
    pool = ObservationWindow("orders", "app", 100, 110, -5, 5)
    database = ObservationWindow("orders", "db", 108, 118, -5, 5)
    return pool, database


def play(policy, case):
    pool, database = read_windows()
    if case == "joint-time-demo":
        return ("订单服务的连接池告警在 [100, 110) ms，数据库采样在 [108, 118) ms。",
                "两个时钟各自可能偏移 -5 至 5 ms。能否确认二者同时发生？",
                "如果两份记录使用同一时钟，答案会改变吗？")
    compare = policy.bound_window_overlap
    if compare is None:
        raise ValueError("需要 LAB-391")
    if case == "joint-time-shared":
        result = compare(pool, replace(database, clock=pool.clock))
        if result != Overlap(2, 2):
            raise ValueError("同一时钟的两个窗口必须一起移动")
        return ("同一时钟下重叠恰好 2 ms，仍无法据此判断因果。",)
    result = compare(pool, database)
    if result != Overlap(0, 10):
        raise ValueError("检查两个窗口完全对齐和完全分离的可能性")
    return (f"不同来源的重叠时长为 {result.minimum_ms} 至 {result.maximum_ms} ms。",
            "不能断言采样覆盖了连接池告警。")
