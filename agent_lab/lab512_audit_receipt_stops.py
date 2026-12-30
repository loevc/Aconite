"""LAB-512 同一组回放在多个时点接受检验，整体误报概率是多少？

容量已固定。假设每次回放是否超限相互独立，超限概率都恰好为 risk。
looks 是事先确定的 (累计回放数 n, 告警门槛 k) 元组，n 严格递增，
1 <= n <= 200，1 <= k <= n+1。每次检查都使用同一序列的前 n 次。
累计超限次数至少为 k 就告警并停止。k=n+1 表示该处不可能告警。

计算每个检查点首次告警的无条件概率，按输入顺序组成元组，保留零值。
返回 (首次告警概率元组, 任一时点告警的总概率, 总概率是否不超过 alpha)。
risk 和整体误报预算 alpha 是 [0, 1] 内的 Fraction。所有概率都用
Fraction。空计划不会告警。无需完成 LAB-511，不要枚举全部回放序列。

提示　类比 Go 的状态机。每轮只跟踪尚未告警的路径，考虑超限次数
相同的路径能否合并。复盘　不同检查点共享历史，为什么不能直接
把各次固定样本检验的尾概率相加作为精确结果？
"""

from fractions import Fraction

HOOK = "audit_receipt_stops"


def solve(risk: Fraction, alpha: Fraction, looks: tuple[tuple[int, int], ...]
          ) -> tuple[tuple[Fraction, ...], Fraction, bool]:
    raise NotImplementedError("TODO LAB-512")


def check():
    f = Fraction
    p = f(1, 2)
    assert solve(p, f(0), ()) == ((), f(0), True)
    looks = ((2, 2), (5, 4))
    assert solve(p, f(1, 4), looks) == ((f(1, 4), f(1, 16)), f(5, 16), False)
    assert solve(p, f(5, 16), looks) == ((f(1, 4), f(1, 16)), f(5, 16), True)
    assert solve(f(1, 3), f(1), ((1, 1), (2, 2), (3, 1))) == (
        (f(1, 3), f(0), f(10, 27)), f(19, 27), True)
    assert solve(f(0), f(0), looks) == ((f(0), f(0)), f(0), True)
    assert solve(f(1), p, ((1, 2), (3, 3), (4, 1))) == ((f(0), f(1), f(0)), f(1), False)
    tiny = f(1, 2**200)
    result = solve(p, tiny, ((200, 200),))
    assert result == ((tiny,), tiny, True)
    assert isinstance(result[0][0], Fraction) and isinstance(result[1], Fraction)
