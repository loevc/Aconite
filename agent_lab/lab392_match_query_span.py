"""LAB-392 客户端查询重试后，数据库执行记录能否对应这一次调用？

本题只处理已经成功同步返回的单次调用。数据库执行必须完整落在客户端
调用中，起点和终点分别允许相等。窗口和时钟规则沿用 LAB-391，两个
窗口单独均合法。service、request_id、call_id 和 attempt 共同标识一次
尝试。任一不同直接返回 QueryMatch("unrelated")，不再核对时钟。

对同一次尝试，令 shift 为数据库时钟校正量减客户端时钟校正量。
两台机器可独立选择各自区间内的整数校正量。同一时钟必须使用同一个
校正量，若两份约束不相容则抛 ValueError。所有时间均为毫秒。

没有任何合法 shift 能令数据库执行完整落入调用时，返回 "impossible"，
两个边界取默认值。若所有合法 shift 都能完整包含，返回 "certain"，
只有部分能则返回 "possible"。后两种情况在 shift_min、shift_max 填入
满足完整包含的最小、最大相对校正量，包含两端。不可枚举校正量。

提示：类比 Java 重试拦截器，先确认调用身份，再把执行区间换到客户端
坐标系。复盘：如果客户端已超时而数据库仍在执行，哪条假设失效了？
"""

from dataclasses import replace

from .joint_diagnosis import ObservationWindow, QueryMatch, QuerySpan

HOOK = "match_query_span"


def solve(client: QuerySpan, server: QuerySpan) -> QueryMatch:
    raise NotImplementedError("TODO LAB-392")


def check():
    app = ObservationWindow("s", "app", 20, 30, -1, 2)
    db = ObservationWindow("s", "db", 22, 26, -2, 4)
    client = QuerySpan("r", "q", 1, app)
    server = replace(client, window=db)

    def check_window(expected, **changes):
        assert solve(client, replace(server, window=replace(db, **changes))) == expected, changes

    check_window(QueryMatch("possible", -2, 4))
    check_window(QueryMatch("certain", -4, 5), start=24, end=25)
    check_window(QueryMatch("possible", 5, 5), start=15, end=25)
    check_window(QueryMatch("impossible"), start=14, end=24)
    check_window(QueryMatch("impossible"), start=20, end=31)
    check_window(QueryMatch("certain", 0, 0), clock="app", offset_min=2)
    check_window(QueryMatch("impossible"), clock="app", start=19)
    check_window(QueryMatch("possible", -2, 4), offset_min=-10**15, offset_max=10**15)
    conflict = replace(db, clock="app", offset_min=3)
    unrelated = QueryMatch("unrelated")
    check_window(unrelated, service="other", clock="app", offset_min=3)
    for change in ({"request_id": "x"}, {"call_id": "x"}, {"attempt": 2}):
        assert solve(client, replace(server, window=conflict, **change)) == unrelated
    try:
        solve(client, replace(server, window=conflict))
    except ValueError:
        return
    raise AssertionError("同一时钟没有共同校正量")
