"""LAB-411 模型提出的告警翻转方案，能否再删一项？

每行是 (实例编号, 已去重轨迹)。current 为完整可行的当前入样概率。
同一实例的所有轨迹共享概率 p，权重均为 1/p。加权慢请求占比达到
threshold 即告警，阈值在 [0, 1] 内。输入类型可信，模型的提案内容待核验。
proposal 是 (实例编号, 新概率) 元组。按优先级返回下列字符串。

1. "invalid"　存在未知或重复实例、新概率等于原值、违反任一轨迹的
   概率闭区间。所有区间都在 (0, 1] 内。先验证完整提案。
2. "unchanged"　无轨迹，或同时应用全部变更后告警状态与原来相同。
3. "redundant"　翻转成功，且至少有一项单独撤销后仍保持翻转。
4. "irreducible"　翻转成功，且单独撤销任一项都会恢复原告警状态。

撤销只恢复该实例的原概率，不调整其他提案项。不得修改输入或调用
LAB-410 的求解器。使用精确分数，期望 O(轨迹数 + 提案项数) 次运算。

提示　类比 Java 服务的增量回滚。记录每个实例对总权重和慢请求权重
的影响，避免每次撤销都遍历全部轨迹。复盘时区分无法删减与全局最少。
"""

from fractions import Fraction

from .trace_sampling import SamplingRange

HOOK = "audit_sampling_flip"


def solve(rows: tuple[tuple[str, SamplingRange], ...], threshold: Fraction,
          current: dict[str, Fraction], proposal: tuple[tuple[str, Fraction], ...]) -> str:
    raise NotImplementedError("TODO LAB-411")


def check():
    one, half, third = Fraction(1), Fraction(1, 2), Fraction(1, 3)
    a, b = ("a", half), ("b", half)
    rows = (("a", SamplingRange("s1", True, third, one)),
            ("a", SamplingRange("s2", True, half, one)),
            ("b", SamplingRange("f1", False, half, one)))
    base = {"a": one, "b": half}
    assert solve((), half, {}, ()) == "unchanged"
    assert solve(rows, half, base, ()) == "unchanged"
    for bad in ((a, a), (("x", half),), (b,), (("a", third),), (a, ("b", Fraction(0)))):
        assert solve(rows, half, base, bad) == "invalid"
    # 起点恰好一半。增大慢请求权重不会解除告警。
    assert solve(rows, half, base, (a,)) == "unchanged"
    assert solve(rows, Fraction(4, 5), base, (a, ("b", one))) == "irreducible"
    assert solve(rows, Fraction(2, 3), base, (("b", one), a)) == "redundant"
    reverse = {"a": half, "b": one}
    assert solve(rows, Fraction(2, 3), reverse, (("a", one), b)) == "irreducible"
    assert base == {"a": one, "b": half} and reverse == {"a": half, "b": one}
