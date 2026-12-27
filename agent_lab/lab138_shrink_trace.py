"""LAB-138 · 删除单个事件，直到不能继续。

keys 为已复现原始失败的唯一事件编号序列。每轮从左到右，依次尝试
删去一个事件，用 reproduces(剩余编号元组) 检查是否复现相同失败。
首个成功删除生效，立即从新序列的最左边重新尝试。整轮未成功就返回
当前元组。允许测试空序列。回调确定且无副作用，无需先测试原序列。
提示　像缩小 Java 集成测试的准备步骤。删去某项后，之前的判断可能失效。
复盘　如果必须同时删除两项才能再缩小，单项删除会停在哪里？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

HOOK = "shrink_trace"


def solve(keys: tuple[str, ...], reproduces: Callable[[tuple[str, ...]], bool]) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-138")


def check():
    hook = Mock(side_effect=[False, True, True, False])
    assert solve(("x", "y", "z"), hook) == ("z",)
    assert hook.call_args_list == [call(("y", "z")), call(("x", "z")), call(("z",)), call(())]
    assert solve(("x", "y"), lambda _: True) == ()
    assert solve(("b", "a"), lambda _: False) == ("b", "a")
    assert solve(("z", "a", "b"), lambda ids: "z" in ids or "a" in ids) == ("a",)
    unused = Mock()
    assert solve((), unused) == ()
    unused.assert_not_called()
