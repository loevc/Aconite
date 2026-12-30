"""LAB-518 报告合计正确，读者按显示值判断是否越过阈值仍会出错吗？

values 为 (总变化, 贡献一, 贡献二, ...) 或 None，各值为 Fraction。
rules 为 (字段下标, 比较符, 阈值) 元组，下标 0 指总变化，其余从 1
开始指向贡献项。比较符为 <、<=、==、>=、> 之一，阈值为 Fraction。
规则合法，同一字段可有多条规则。limit 是 0 至 6 的整数。

若 values 为 None，不调用 render，直接返回 None。否则从 0 位小数
开始逐位尝试，最多到 limit。每档调用一次 render(values, digits)，
取得按 LAB-517 平衡舍入的十进制字符串元组。用原始值和显示值
分别与同一精确阈值比较，要求每条规则的真假保持不变。

首次满足时立即返回 (小数位数, 原样显示元组)。没有合适精度则返回
None，交给上层说明精度不足。渲染异常原样传播。不要使用浮点数、
eval 或自行改写渲染结果。无需完成 LAB-517。

提示　类比 Java 的 BigDecimal(String)，Python 的 Fraction 可直接
读取十进制字符串。复盘　0.451 与 0.45 比较时，保留一位和两位
小数的结论如何变化？为什么不能对小数位数直接二分查找？
"""

from collections.abc import Callable
from fractions import Fraction

HOOK = "select_receipt_precision"
Rule = tuple[int, str, Fraction]


def solve(values: tuple[Fraction, ...] | None, rules: tuple[Rule, ...], limit: int,
          render: Callable) -> tuple[int, tuple[str, ...]] | None:
    raise NotImplementedError("TODO LAB-518")


def check():
    from unittest.mock import Mock, call

    f = Fraction
    values = (f("0.451"), f("0.451"))
    render = Mock(side_effect=[("0", "0"), ("0.5", "0.5")])
    assert solve(None, (), 6, render) is None
    render.assert_not_called()
    rules = ((0, ">", f("0.45")), (1, "<=", f("0.45")))
    assert solve(values, rules, 5, render) == (1, ("0.5", "0.5"))
    assert render.call_args_list == [call(values, 0), call(values, 1)]
    thirds = (f(1), f(1, 3), f(1, 3), f(1, 3))
    render = Mock(side_effect=[("1", "1", "0", "0"), ("1.0", "0.4", "0.3", "0.3"),
                               ("1.00", "0.34", "0.33", "0.33")])
    assert solve(thirds, ((1, "<", f("0.35")), (2, ">=", f("0.32"))), 2, render) == (
        2, ("1.00", "0.34", "0.33", "0.33"))
    render = Mock(return_value=("1", "1", "0", "0"))
    assert solve(thirds, ((1, "==", f(1, 3)),), 0, render) is None
    assert solve(thirds, (), 0, render) == (0, render.return_value)
    close = (f(1) - f(1, 10**50),) * 2
    assert solve(close, ((0, ">=", f(1)),), 0, Mock(return_value=("1", "1"))) is None
    error = ValueError("精确值不平衡")
    try:
        solve(values, (), 1, Mock(side_effect=error))
    except ValueError as exc:
        assert exc is error
    else:
        raise AssertionError("不能吞掉渲染错误")
