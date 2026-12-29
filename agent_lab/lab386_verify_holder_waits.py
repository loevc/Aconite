"""LAB-386 外部调用持续七毫秒，能证明持有连接的线程等了多久？

parts 为 LAB-385 返回的可信非查询时间片，按时间排列，可能有空档。
waits 是线程同步等待单个外部调用的追踪记录，时钟相同，左闭右开。
先忽略其他 request_id。本请求内 span_id 可信，时间须为非负整数且
start < end，排除 bool。所有本请求记录都要检查，违规抛 ValueError。

只统计 parts 覆盖的时间。每一时刻把正在等待的目标编号去重，同一目标
可以有多条重叠记录。按以下互斥规则汇总 WaitEvidence 的四项时长。

* confirmed_ms 只有一个等待目标，且在当前片的活跃调用中。
* overlap_only_ms 没有等待记录，但有活跃调用。
* uncovered_ms 既没有等待记录，也没有活跃调用。
* conflict_ms 有多个不同等待目标，或有等待目标不在活跃调用中。

本题假设持有线程同一时刻只能同步等待一个目标。冲突只影响实际重叠
时段。片段之间的空档不计入任何类别。不能逐毫秒展开。
提示：类比 Java 线程在 Future.get() 处等待，区分任务运行和调用方阻塞。
复盘：若多条记录覆盖同一目标，最早一条结束时能否直接移除该目标？
"""

from dataclasses import replace

from .pool_trace import ActivitySlice, SyncWait, WaitEvidence

HOOK = "verify_holder_waits"


def solve(request_id: str, parts: tuple[ActivitySlice, ...],
          waits: tuple[SyncWait, ...]) -> WaitEvidence:
    raise NotImplementedError("TODO LAB-386")


def check():
    parts = (ActivitySlice(1, 3, ()), ActivitySlice(3, 8, ("x", "y")),
             ActivitySlice(10, 15, ("y",)), ActivitySlice(15, 16, ()))
    x = SyncWait("a", "x", 2, 6)
    extra = replace(x, start=4, end=7)
    y = SyncWait("a", "y", 6, 12)
    other = SyncWait("b", "x", 5, 0)
    assert solve("a", parts, ()) == WaitEvidence(0, 10, 3, 0)
    assert solve("a", parts, (x, extra, x, other)) == WaitEvidence(4, 6, 2, 1)
    assert solve("a", parts, (y, extra, x)) == WaitEvidence(6, 3, 2, 2)
    assert solve("a", parts, (replace(y, start=8, end=10),)) == WaitEvidence(0, 10, 3, 0)
    assert solve("a", parts, (replace(y, start=0, end=20),)) == WaitEvidence(10, 0, 0, 3)
    assert solve("a", (), (x,)) == WaitEvidence(0, 0, 0, 0)
    huge = 10**15
    assert solve("a", (ActivitySlice(0, huge, ("x",)),), (x,)) == WaitEvidence(4, huge - 4, 0, 0)
    for bad in (replace(x, start=True), replace(x, end=6.0), replace(x, start=-1),
                replace(x, start=6), replace(x, start=9)):
        try:
            solve("a", (), (other, bad))
        except ValueError:
            continue
        raise AssertionError("没有目标时间片也要检查本请求的等待记录")
