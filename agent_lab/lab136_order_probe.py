"""LAB-136 · 找出对证据顺序敏感的审核结论。

layouts 和 keys 分别为互不重复的排列名、样本名。按给出的排列顺序，
在每个排列内按 keys 顺序调用 evaluate(layout, key) 获取审核码。
每种组合调用一次，发现差异也必须跑完。按 keys 原顺序返回在不同排列
下得到过不同审核码的样本名元组。同一问题只报一次。没有排列或样本时
没有差异。不要依赖固定排列数量、审核码种类或正确答案。
提示　类比 Go 表驱动测试的两层子测试，考虑每个样本需要保留哪些状态。
复盘　如果所有排列都放过了错误的因果断言，哪一项指标能发现它？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

HOOK = "order_probe"


def solve(layouts: tuple[str, ...], keys: tuple[str, ...],
          evaluate: Callable[[str, str], str]) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-136")


def check():
    layouts, keys = ("r", "s", "t"), ("z", "a", "m")
    probe = Mock(side_effect=["refs", "metric", "ok",
                              "refs", "amount", "ok",
                              "cause", "refs", "ok"])
    assert solve(layouts, keys, probe) == ("z", "a"), "按输入顺序，不能按首次出错顺序"
    assert probe.call_args_list == [call(name, k) for name in layouts for k in keys]
    stable = Mock(return_value="cause")
    assert solve((), keys, stable) == ()
    assert solve(layouts, (), stable) == ()
    stable.assert_not_called()
    assert solve(("r",), keys, stable) == ()
    assert stable.call_count == 3
    assert solve(layouts, keys, stable) == ()
    assert stable.call_count == 12
