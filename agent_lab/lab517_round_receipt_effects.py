"""LAB-517 Agent 报告里的贡献项分别保留两位小数，为什么加不回总变化？

values 是 (总变化, 贡献一, 贡献二, ...) 或 None。各项均为有符号
Fraction，至少一项贡献。digits 为 0 至 6 的整数。若输入为 None
则返回 None。若精确贡献之和与总变化不同，抛 ValueError，即使
显示时差异会消失也不能掩盖。无需完成 LAB-516。

以 10 的负 digits 次方为显示单位。总变化按最近单位舍入，恰好
居中时取偶数单位。每项贡献只能取相邻的向下或向上整数单位，
已精确的项保持不变。要求显示后的贡献之和等于显示后的总变化，
并让各贡献绝对舍入误差之和最小。若仍有多解，优先让输入顺序
靠前的贡献向上取整。向上指向正无穷方向，负数也一样。

按输入顺序返回定点十进制字符串元组。小数位补足 digits 位，零位
时无小数点，不带正号、负零或科学计数法。全程不用浮点数。
提示　类比 Java BigDecimal 的 FLOOR 和 HALF_EVEN。思考给某一项
增加一个显示单位，绝对误差会变化多少。复盘　为何应保留精确值
供后续计算，而只在生成报告时调整尾差？
"""

from fractions import Fraction

HOOK = "round_receipt_effects"


def solve(values: tuple[Fraction, ...] | None, digits: int) -> tuple[str, ...] | None:
    raise NotImplementedError("TODO LAB-517")


def check():
    f = Fraction
    assert solve(None, 2) is None
    assert solve((f(4, 9), f(-17, 18), f(25, 18)), 2) == ("0.44", "-0.95", "1.39")
    assert solve((f(1), f(1, 3), f(1, 3), f(1, 3)), 2) == ("1.00", "0.34", "0.33", "0.33")
    assert solve((f(0), f(-1, 2), f(1, 2)), 0) == ("0", "0", "0")
    assert solve((f(-5, 2), f(-5, 2)), 0) == ("-2", "-2")
    assert solve((f(7, 2), f(7, 2)), 0) == ("4", "4")
    assert solve((f(0), f(-1, 1000), f(1, 1000)), 2) == ("0.00", "0.00", "0.00")
    huge = 10**60
    assert solve((f(1), f(huge), f(1 - huge)), 1) == ("1.0", f"{huge}.0", f"{1 - huge}.0")
    try:
        solve((f(1), f(1), f(1, 10000)), 2)
    except ValueError:
        pass
    else:
        raise AssertionError("精确值不平衡时不能用显示精度掩盖")
