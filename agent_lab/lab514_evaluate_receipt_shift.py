"""LAB-514 风险在回放中途升高，已校准的告警计划多久能发现？

looks 是非空的 (检查时刻 n, 门槛 k) 元组，n 严格递增且不超过 200，
1 <= k <= n+1。回放从 1 开始且相互独立。第 change 次之前的超限
概率为 before，从第 change 次起为 after，均为 [0, 1] 内的 Fraction。
change 在 1 和最终检查时刻之间，含两端。变化时不清零累计超限次数。

仅在检查点判断，累计超限次数达到或超过门槛即告警并停止，否则执行到
最终检查。返回 (提前误报概率, 变化后检出概率, 全程未告警概率,
检出条件下的平均延迟, 全部路径的平均回放次数)。前三项为无条件
概率，按首次告警时刻分类。恰在 change 告警算检出，延迟为 1。
时刻 n 检出的延迟为 n - change + 1。检出概率为零时平均延迟返回
None。未告警的路径也消耗全部回放次数。

所有数值结果用 Fraction。无需完成 LAB-513，不能枚举所有路径。
提示　类比 Go 服务排查中的耗时统计。先标出每项指标的分母，区分
已停止路径和仍需回放的路径。复盘　若只报告检出时的平均延迟，
一个经常漏报的计划会显得很快吗？
"""

from fractions import Fraction

HOOK = "evaluate_receipt_shift"
Metrics = tuple[Fraction, Fraction, Fraction, Fraction | None, Fraction]


def solve(before: Fraction, after: Fraction, change: int,
          looks: tuple[tuple[int, int], ...]) -> Metrics:
    raise NotImplementedError("TODO LAB-514")


def check():
    f = Fraction
    looks = ((2, 3), (3, 3), (5, 4))
    result = solve(f(1, 2), f(3, 4), 3, looks)
    assert result == (f(0), f(111, 256), f(145, 256), f(79, 37), f(37, 8))
    assert all(isinstance(x, Fraction) for x in result)
    assert solve(f(1, 2), f(3, 4), 4, looks) == (
        f(1, 8), f(27, 128), f(85, 128), f(2), f(19, 4))
    assert solve(f(1), f(1), 2, ((1, 1), (2, 2))) == (f(1), f(0), f(0), None, f(1))
    assert solve(f(0), f(1), 1, ((1, 1), (4, 3))) == (f(0), f(1), f(0), f(1), f(1))
    assert solve(f(0), f(1), 5, ((3, 1), (5, 2))) == (f(0), f(0), f(1), None, f(5))
    tiny = f(1, 2**200)
    assert solve(f(0), f(1, 2), 1, ((200, 200),)) == (f(0), tiny, 1 - tiny, f(200), f(200))
