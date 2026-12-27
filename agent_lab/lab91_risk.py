"""LAB-91 · 选错原因和暂缓判断，哪种代价更低？

belief 是 storage 的概率。断言 storage 却实际为 quota 时损失 false_storage，
断言 quota 却实际为 storage 时损失 missed_storage。判断正确损失零。
选择 review 固定损失 review 点，表示暂缓判断。三项成本均为非负整数。
返回期望损失最小的 (动作名, 期望损失 Fraction)。平局依次优先 review、
storage、quota。review 只代表本地建议，不发消息。
提示　类比 Java 业务决策表，按真实原因给每种动作写出两列损失。
复盘　如果漏报代价比误报代价大得多，为什么不能直接拿 50% 当决策阈值？
"""

from fractions import Fraction

from .uncertainty import Loss

HOOK = "risk"


def solve(belief: Fraction, loss: Loss) -> tuple[str, Fraction]:
    raise NotImplementedError("TODO LAB-91")


def check():
    f = Fraction
    result = solve(f(1, 3), Loss(2, 10, 3))
    assert result == ("storage", f(4, 3)) and isinstance(result[1], Fraction)
    assert solve(f(1, 3), Loss(10, 2, 3)) == ("quota", f(2, 3))
    assert solve(f(1, 2), Loss(8, 8, 3)) == ("review", 3)
    assert solve(f(1, 2), Loss(6, 6, 3)) == ("review", 3), "三方平局"
    assert solve(f(1, 2), Loss(4, 4, 3)) == ("storage", 2), "两个原因平局"
    assert solve(f(0), Loss(2, 3, 1)) == ("quota", 0)
    assert solve(f(1), Loss(2, 3, 1)) == ("storage", 0)
