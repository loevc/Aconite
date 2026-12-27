"""LAB-222 Agent 从中断处直接取第 index 个候选。

每轮按给定顺序任选一项，最后一轮变化最快。序号从 0 开始，忽略空间与额度。
返回各轮 Choice 组成的元组。超过最后一个候选时返回 None。
零轮有一个空计划，含空轮则没有计划。index 必须为非负 int，拒绝 bool，
非法时优先抛 ValueError。不得展开笛卡尔积或遍历前缀，操作次数随轮数线性增长。

提示：类比 Java 多维数组的一维下标，思考各维长度不一致时如何进位。
复盘：如果按 code 排序，原先保存的序号还能指向同一个候选吗？
"""

from .write_quota import Choice, Waves

HOOK = "plan_at"


def solve(waves: Waves, index: int) -> tuple[Choice, ...] | None:
    raise NotImplementedError("TODO LAB-222")


def check():
    z, a, b = (Choice(name, ()) for name in "zab")
    waves = ((z, a), (a, b, z))
    assert solve(waves, 0) == (z, a)
    assert solve(waves, 2) == (z, z)
    assert solve(waves, 3) == (a, a)
    assert solve(waves, 5) == (a, z)
    assert solve(waves, 6) is None
    assert solve((), 0) == () and solve((), 1) is None
    assert solve(((z,), (), (a,)), 0) is None
    assert solve(((z, a),) * 64, 2**63) == (a,) + (z,) * 63
    for bad in (-1, False, 0.0):
        try:
            solve(((),), bad)
        except ValueError:
            continue
        raise AssertionError("应先拒绝非法序号")
