"""LAB-414 每项配置都有人支持，整份快照也能引用吗？

target 是待验证的 {实例编号: 精确入样概率}，revision 为指定配置版本。
reports 每条为 (版本, 已认证副本编号, 实例编号, 概率下限, 概率上限)。
概率和闭区间均合法，required 为正整数。工单要求每个引用的副本都能
独立支持整个 target。空目标或支持不足返回 None。

先忽略其他版本与目标外实例。一个副本必须覆盖目标中每个实例，且每个
目标概率都落在对应闭区间内。同副本同实例重复同一区间只算一次。
若该副本对任一目标实例给出不同区间，即使都包含目标值，也取消该副本
对整份快照的资格。处理完整批后，从合格副本中按字典序取最小的
required 个编号，以升序元组返回。输入顺序不影响结果。

提示　类比 Java 后端的关系除法查询，区分记录数和不同实例数。
不要构造所有副本与实例的笛卡尔积。本题独立于 LAB-413。
复盘　为何分别保存每个实例的支持区间，可能不足以完成本次核验？
"""

from fractions import Fraction

HOOK = "witness_sampling_snapshot"


def solve(target: dict[str, Fraction], revision: int,
          reports: tuple[tuple[int, str, str, Fraction, Fraction], ...],
          required: int) -> tuple[str, ...] | None:
    raise NotImplementedError("TODO LAB-414")


def check():
    half, one = Fraction(1, 2), Fraction(1)
    target = {"x": half, "y": one}
    x = (7, "a", "x", half, one)
    y = (7, "a", "y", half, one)
    b = ((7, "b", "x", half, half), (7, "b", "y", one, one))
    c = ((7, "c", "x", half, one), (7, "c", "y", one, one))
    assert solve({}, 7, b, 1) is None
    assert solve(target, 7, (x, x, (6, "a", "y", one, one), *b), 2) is None
    assert solve(target, 7, (x, (7, "a", "y", half, half)), 1) is None
    batch = (*c, *b, x, y, x, (6, "a", "x", one, one),
             (7, "a", "z", half, half), (7, "a", "z", one, one))
    assert solve(target, 7, batch, 2) == solve(target, 7, batch[::-1], 2) == ("a", "b")
    conflict = (*batch, (7, "a", "x", half, half), x)
    assert solve(target, 7, conflict, 2) == ("b", "c")
    assert solve(target, 7, conflict, 3) is None
