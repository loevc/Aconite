"""LAB-67 · 总体改善不能掩盖关键任务退步。

old 与 new 是任务名到全部通过概率的映射。按任务名配对，禁止依赖迭代顺序。
任一输入为空、任务集不一致、关键任务缺失、概率超出闭区间 [0, 1] 均抛 ValueError。
先检查输入，再给评测建议。任一关键任务退步或等权平均分降低返回 reject。
其余情况中，等权平均分上升返回 promote，持平返回 hold。不得修改输入。
提示　像 Go 表驱动测试一样以用例名关联两轮结果，保持 Fraction 精度。
复盘　样本只有三条时，哪些证据仍不足以支持真实发布决策？
"""

from fractions import Fraction

HOOK = "gate"


def solve(old: dict[str, Fraction], new: dict[str, Fraction],
          critical: frozenset[str]) -> str:
    raise NotImplementedError("TODO LAB-67")


def check():
    one, zero, half = Fraction(1), Fraction(0), Fraction(1, 2)
    old = {"a": one, "b": zero}
    new = {"b": one, "a": half}
    key = frozenset({"a"})
    assert solve(old, new, key) == "reject", "关键回退优先"
    assert solve(old, new, frozenset()) == "promote"
    assert solve(new, old, key) == "reject", "总体下降"
    assert solve(old, {"b": half, "a": half}, frozenset()) == "hold"
    assert solve(old, {"a": one, "b": Fraction(1, 10**20)}, key) == "promote"
    assert old == {"a": one, "b": zero} and new == {"b": one, "a": half}
    for left, right, keys in (({}, {}, frozenset()), (old, {"a": one, "c": zero}, key),
                              (old, new, frozenset({"c"})), (old, dict(new, b=-one), key),
                              (dict(old, a=one + one), new, key)):
        try:
            solve(left, right, keys)
        except ValueError:
            continue
        raise AssertionError("不可比较的数据必须报错")
