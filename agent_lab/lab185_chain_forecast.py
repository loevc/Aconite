"""LAB-185 一条备用调用链有多大机会成功，平均付多少钱？

names 为无重复的工具名序列，costs 包含每个工具的正整数价格。
从左到右，实际发出就全额计费，首次成功停止，否则超时后继续。
对每个有机会执行的工具按顺序调用一次 lookup(之前超时的工具集合, 当前工具名)，
得到在此前提下成功的条件概率。零概率到达的后缀禁止查询。
若可达分支返回 None，说明观测模型自相矛盾，抛 ValueError。
返回 Forecast，两个字段都用 Fraction。空计划成功率与费用均为零。

提示：类比 Go 中逐层调用备用服务。给每个调用入口标出流入该层的请求比例。
复盘：一个工具即使从未成功，是否也可能增加平均费用？
"""

from collections.abc import Callable
from fractions import Fraction
from unittest.mock import Mock, call

from .shared_outages import Forecast

HOOK = "chain_forecast"


def solve(names: tuple[str, ...], costs: dict[str, int],
          lookup: Callable[[frozenset[str], str], Fraction | None]) -> Forecast:
    raise NotImplementedError("TODO LAB-185")


def check():
    costs = {"a": 2, "b": 3, "c": 5}
    assert solve((), costs, Mock(side_effect=AssertionError)) == Forecast(Fraction(0), Fraction(0))
    query = Mock(side_effect=[Fraction(1, 3), Fraction(1)])
    result = solve(("a", "b", "c"), costs, query)
    assert isinstance(result.success, Fraction) and isinstance(result.cost, Fraction)
    assert result == Forecast(Fraction(1), Fraction(4))
    assert query.call_args_list == [call(frozenset(), "a"), call(frozenset("a"), "b")]
    query = Mock(side_effect=[Fraction(0), Fraction(1, 2), Fraction(1, 3)])
    assert solve(("a", "b", "c"), costs, query) == Forecast(Fraction(2, 3), Fraction(15, 2))
    query.assert_called_with(frozenset("ab"), "c")
    try:
        solve(("a",), costs, Mock(return_value=None))
    except ValueError:
        pass
    else:
        raise AssertionError("可达路径缺少概率")
