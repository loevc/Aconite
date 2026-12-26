"""LAB-11 · 发现行为回归，即使最后的回答看起来正确。

逐项比较同一条 Trial 内的预期轨迹和实测轨迹。返回所有不符的场景名组成的元组，
保持回放顺序。工具尝试序列、成功观察的工具序列、累计决策步数都要精确一致。
场景名唯一。空输入返回空元组。不得写死特定场景或只比较次数。
提示　类比 Go 的表驱动测试，先检查两个 Trace 的字段定义。
复盘　为何 denied 场景没有取得全部观察也可以通过？轨迹一致能保证回答正确吗？
"""

from .replay import Trace, Trial

HOOK = "regressions"


def solve(trials: tuple[Trial, ...]) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-11")


def check():
    expected = Trace(("a", "b"), ("a", "b"), 3)
    good = Trial("good", expected, Trace(("a", "b"), ("a", "b"), 3))
    wrong = Trial("z", expected, Trace(("b", "a"), ("a", "b"), 3))
    missing = Trial("a", expected, Trace(("a", "b"), ("a",), 3))
    late = Trial("late", expected, Trace(("a", "b"), ("a", "b"), 4))
    assert solve(()) == (), "无场景"
    assert solve((good,)) == (), "值相等"
    assert solve((wrong, good, missing, late)) == ("z", "a", "late"), "顺序与差异"
    assert solve((Trial("repeat", expected, Trace(("a", "a", "b"), ("a", "b"), 3)),)) == (
        "repeat",
    ), "重复调用不能被集合去重"
