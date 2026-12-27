"""LAB-113 · 并行工具调用有重叠，不能把两段耗时都从父调用中扣掉。

spans 是合法的调用树，顺序任意，key 唯一且目标存在。所有时间为整数毫秒，
使用 [start,end)，子区间完全位于父区间内，允许零时长和兄弟重叠。
返回目标区间中没有任何直接子调用在运行的毫秒数。不要重复扣除孙节点。
不按毫秒展开，不修改输入。这里衡量的是未被子调用覆盖的墙钟时间。
提示　类比 Go trace 时间轴，画出父区间后只给直接子区间涂色，重叠部分只涂一次。
复盘　若父任务在等待一个未记录的队列，这段时间会计入哪里？
"""

from .latency import Span

HOOK = "exclusive"


def solve(spans: tuple[Span, ...], key: str) -> int:
    raise NotImplementedError("TODO LAB-113")


def check():
    rows = (Span("z", "root", 17, 20), Span("root", None, 10, 30),
            Span("a", "root", 12, 19), Span("io", "a", 13, 15),
            Span("b", "root", 14, 16), Span("c", "root", 20, 24),
            Span("d", "root", 28, 28))
    assert solve(rows, "root") == 8, "嵌套、重叠和相邻"
    assert solve(rows[::-1], "a") == 5, "只扣直接子调用"
    assert solve(rows, "b") == 2
    assert solve(rows, "d") == 0
    assert solve((Span("r", None, 0, 10**12), Span("x", "r", 1, 10**12)), "r") == 1
