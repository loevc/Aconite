"""LAB-391 看似同时的数据库采样与连接池告警，实际重叠了多久？

两个 ObservationWindow 分别使用各自的本地毫秒时钟。实际窗口为
[start + d, end + d)，整数 d 可以取闭区间 [offset_min, offset_max]
内任意值。每个窗口整体平移，不改变长度，转换后允许负时刻。

service 和 clock 是可信非空标识。不同服务不能联合诊断。所有时间字段
必须为整数，排除 bool，且 0 <= start < end，offset_min <= offset_max。
若 clock 相同，两份记录共享同一个 d，须同时满足两份偏移约束。
若 clock 不同，两个偏移可以独立选择。违规或共享约束无解时抛 ValueError。

返回所有合法偏移下重叠时长可达到的最小值和最大值 Overlap。相接但未
相交时重叠为零。必须使用常数时间和空间，不得枚举毫秒或所有偏移。

提示：类比 Go 服务用不同机器的日志重建事件。试把其中一个窗口固定，
画出另一个窗口从左往右移动时重叠长度的变化。最大值会只出现在端点吗？
复盘：即使两个窗口完全重合，能否证明当前数据库查询导致了排队？
"""

from dataclasses import replace

from .joint_diagnosis import ObservationWindow, Overlap

HOOK = "bound_window_overlap"


def solve(pool: ObservationWindow, database: ObservationWindow) -> Overlap:
    raise NotImplementedError("TODO LAB-391")


def check():
    a = ObservationWindow("s", "a", 10, 20, -2, 3)
    b = ObservationWindow("s", "b", 17, 23, -1, 2)
    for other, expected in (
        (b, Overlap(0, 6)),
        (replace(b, clock="a"), Overlap(3, 3)),
        (replace(b, clock="a", offset_min=3, offset_max=7), Overlap(3, 3)),
        (replace(b, start=12, end=18), Overlap(4, 6)),
        (replace(b, start=24, end=28), Overlap(0, 0)),
        (replace(b, start=3, end=7), Overlap(0, 1)),
        (replace(b, offset_min=-10**15, offset_max=10**15), Overlap(0, 6)),
    ):
        assert solve(a, other) == solve(other, a) == expected
    negative = replace(a, offset_min=-50, offset_max=-50)
    assert solve(negative, replace(negative, clock="x")) == Overlap(10, 10)
    for bad in (replace(b, service="other"), replace(b, clock="a", offset_min=4, offset_max=6),
                replace(b, start=-1), replace(b, start=23), replace(b, end=15),
                replace(b, offset_min=3), replace(b, start=True), replace(b, end=23.0),
                replace(b, offset_min=False), replace(b, offset_max=2.0)):
        for pair in ((a, bad), (bad, a)):
            try:
                solve(*pair)
            except ValueError:
                continue
            raise AssertionError(f"应拒绝无法比较的窗口 {pair!r}")
