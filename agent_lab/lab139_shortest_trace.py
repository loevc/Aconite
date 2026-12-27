"""LAB-139 · 在短轨迹中找出最短复现步骤。

keys 是已确认复现的有序事件编号元组，编号唯一，长度最多 12。
依次检查保留 0 项、1 项、2 项……的子序列。同长度按原始下标组合的
字典序尝试，保留原顺序，不按编号文本排序。对每个候选调用 reproduces
一次，首个复现就立即返回。完整序列已知能复现，直接返回，无需再调用。
提示　Python 标准库 itertools 中有按输入位置生成组合的工具。
复盘　当长度从 12 增加到 24 时，最坏情况下的回放次数会增长多少？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

HOOK = "shortest_trace"


def solve(keys: tuple[str, ...], reproduces: Callable[[tuple[str, ...]], bool]) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-139")


def check():
    keys = ("z", "a", "m")
    hook = Mock(side_effect=lambda ids: ids in (("z", "m"), ("a", "m"), keys))
    assert solve(keys, hook) == ("z", "m")
    assert hook.call_args_list == [call(()), call(("z",)), call(("a",)), call(("m",)),
                                   call(("z", "a")), call(("z", "m"))]
    assert solve(keys, lambda ids: ids in (("z", "a"), ("m",), keys)) == ("m",)
    assert solve(keys, lambda _: True) == ()
    never = Mock(return_value=False)
    assert solve((), never) == ()
    never.assert_not_called()
    assert solve(keys, never) == keys
    assert never.call_count == 7
