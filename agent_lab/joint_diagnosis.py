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


@dataclass(frozen=True)
class QuerySpan:
    request_id: str
    call_id: str
    attempt: int
    window: ObservationWindow


@dataclass(frozen=True)
class QueryMatch:
    status: str
    shift_min: int | None = None
    shift_max: int | None = None


CASES = {"joint-match-demo": (), "joint-match-retry": (392,), "joint-match-flow": (391, 392),
         "joint-time-demo": (), "joint-time-shared": (391,), "joint-time-independent": (391,)}


def read_windows():
    pool = ObservationWindow("orders", "app", 100, 110, -5, 5)
    database = ObservationWindow("orders", "db", 108, 118, -5, 5)
    return pool, database


def match_scene(policy, case):
    if case == "joint-match-demo":
        return ("客户端订单请求 R 的查询 Q 第 2 次尝试在 [100, 110) ms 成功返回。",
                "数据库同次执行为 [108, 114) ms，两台机器各允许 ±5 ms 偏移。",
                "执行能完整落在客户端调用内吗？若记录属于第 1 次尝试呢？")
    match = policy.match_query_span
    if match is None:
        raise ValueError("需要 LAB-392")
    app, db = read_windows()
    client = QuerySpan("R", "Q", 2, app)
    server = QuerySpan("R", "Q", 2, replace(db, end=114))
    if match(client, replace(server, attempt=1)) != QueryMatch("unrelated"):
        raise ValueError("同一逻辑调用的重试必须分开核对")
    if match(client, server) != QueryMatch("possible", -8, -4):
        raise ValueError("检查偏移方向和完整包含的两个端点")
    lines = ("仅第 2 次尝试可关联，数据库相对客户端的校正量须在 [-8, -4] ms。",)
    if case == "joint-match-flow":
        if policy.bound_window_overlap is None:
            raise ValueError("需要 LAB-391")
        long = replace(server, window=replace(db, start=99, end=111))
        if policy.bound_window_overlap(app, long.window) != Overlap(1, 10):
            raise ValueError("复核两个时钟允许的最小与最大重叠")
        if match(client, long) != QueryMatch("impossible"):
            raise ValueError("有重叠也不能把 12 ms 的执行放进 10 ms 的调用")
        return (*lines, "另一份记录必然与调用重叠，但执行过长，应暂停关联并核对记录。")
    return lines


def play(policy, case):
    if case.startswith("joint-match-"):
        return match_scene(policy, case)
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
