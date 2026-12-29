"""LAB-385 外部调用并行发生，怎样给连接持有者的非查询时间标注证据？

trace、slices、capacity 和 incident 来自 LAB-384 同一份可信回放。
只处理 trace 这一条申请。在事件内取满池且有人等待、该请求持有连接、
且不处于查询调用中的时段。所有区间左闭右开。不要跨越查询或恢复间隔。

calls 为同一时钟上的外部调用，允许早于获取连接或晚于归还，也允许并行。
先忽略其他 request_id 的所有记录。本请求内 span_id 为可信非空字符串，
相同编号的完全相同记录只计一次。起止是非负整数毫秒，排除 bool，
且 start < end。时刻非法或编号内容冲突一律抛 ValueError，即使与目标
区间无交集。原 trace 中的重复查询记录按 LAB-381 的约定处理。

返回按时间升序的 ActivitySlice 元组，完整覆盖上述非查询时段。每段 spans
为当时覆盖该段的所有外部调用编号，去重并按字典序升序。没有记录的段
用空元组标注。相邻且 spans 相同的段必须合并。没有目标时段则返回 ()。
不得逐毫秒展开。时间上的重叠本身不能证明因果关系。

提示：类比 Java 的异步追踪，先划出可分析的时间，再观察活跃 span 集合。
复盘：若把每个外部调用的覆盖时长直接相加，结果为何可能大于非查询时长？
"""

from dataclasses import replace

from .pool_trace import ActivitySlice, Checkout, ExternalCall, PoolIncident, PoolSlice, QueryCall

HOOK = "trace_holder_activity"


def solve(trace: Checkout, slices: tuple[PoolSlice, ...], capacity: int,
          incident: PoolIncident, calls: tuple[ExternalCall, ...]) -> tuple[ActivitySlice, ...]:
    raise NotImplementedError("TODO LAB-385")


def check():
    q = QueryCall("q", 4, 6)
    trace = Checkout("a", 0, 2, 12, (q, q))
    slices = (PoolSlice(0, 1, 1, 1), PoolSlice(1, 3, 1, 2), PoolSlice(3, 7, 1, 1),
              PoolSlice(7, 8, 1, 0), PoolSlice(8, 10, 1, 2), PoolSlice(10, 13, 1, 1))
    event = PoolIncident(0, 13, 5, 12, 2, 16)
    x = ExternalCall("a", "x", 0, 10)
    y = ExternalCall("a", "y", 3, 9)
    other = ExternalCall("b", "x", 14, 0)
    parts = (ActivitySlice(2, 3, ("x",)), ActivitySlice(3, 4, ("x", "y")),
             ActivitySlice(6, 7, ("x", "y")), ActivitySlice(8, 9, ("x", "y")),
             ActivitySlice(9, 10, ("x",)), ActivitySlice(10, 12, ()))
    assert solve(trace, slices, 1, event, (y, x, other, x)) == parts
    assert solve(trace, slices, 1, event, ()) == (
        ActivitySlice(2, 4, ()), ActivitySlice(6, 7, ()), ActivitySlice(8, 12, ()))
    assert solve(Checkout("b", 1, None, 3), slices, 1, event, (x,)) == ()
    huge = 10**15
    assert solve(Checkout("a", 0, 0, huge), (PoolSlice(0, huge, 1, 1),), 1,
                 PoolIncident(0, huge, 1, huge, 1, huge), ()) == (ActivitySlice(0, huge, ()),)
    for bad in (replace(x, start=False), replace(x, end=10.0), replace(x, end=11),
                ExternalCall("a", "z", -1, 2), ExternalCall("a", "z", 14, 14),
                ExternalCall("a", "z", 18, 17)):
        try:
            solve(trace, slices, 1, event, (x, bad))
        except ValueError:
            continue
        raise AssertionError(f"应拒绝非法或矛盾的外部调用 {bad!r}")
