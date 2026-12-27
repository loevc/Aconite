"""LAB-249 把离线评测建议变成单次请求的修订上限。

evidence 来自 248，比较一次与两次修订。基线允许一次，只有 robust 为真才允许两次，
绝不外推到更多次数。现场可用点数和时间均为扣除工具与初稿开销后的余额。
先为最终答复留出 render_ms，连这一步都无法完成则返回 None。否则返回满足点数、
时间和评测上限的最大整数次数，允许恰好用完。0 表示仍能作答，只能本地处理。
Limits 各字段均须为非负 int，排除 bool，per_attempt 和 attempt_ms 严格为正。
先校验全部字段，非法时抛 ValueError。输入只读。

提示：类似 Go 请求的 deadline，把响应写回时间和上游调用时间分开计算。
复盘：为什么 248 的 1/4 点收益折算不能直接当作本次调用的扣费金额？
"""

from dataclasses import replace
from fractions import Fraction

from .answer_run import ROOM, Limits
from .repair_bench import Sensitivity

HOOK = "repair_allowance"


def solve(evidence: Sensitivity, limits: Limits) -> int | None:
    raise NotImplementedError("TODO LAB-249")


def check():
    wide = Sensitivity(Fraction(1, 2), Fraction(3, 8), ("a", "b"), True)
    thin = Sensitivity(Fraction(1, 6), Fraction(-1, 8), ("a",), False)
    assert solve(wide, ROOM) == 2 and solve(thin, ROOM) == 1
    assert solve(wide, replace(ROOM, remaining_ms=89)) == 1
    assert solve(wide, replace(ROOM, credits=5)) == 1
    assert solve(wide, replace(ROOM, remaining_ms=10)) == 0
    assert solve(wide, replace(ROOM, credits=0)) == 0
    assert solve(thin, replace(ROOM, remaining_ms=9)) is None
    assert solve(wide, Limits(100, 1, 100, 1, 0)) == 2
    for field, value in (("credits", True), ("credits", -1), ("per_attempt", 0), ("attempt_ms", 0),
                         ("render_ms", -1), ("remaining_ms", 90.0)):
        try:
            solve(wide, replace(ROOM, **{field: value}))
        except ValueError:
            continue
        raise AssertionError(field)
