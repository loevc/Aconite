"""LAB-192 证据足够就停止购买监测页。

先调用 assess(initial)，得到 (Review, 每个请求的增益宽度)。若建议已为 switch
或 keep，立即返回该字符串。否则用初始宽度调用一次 choose，得到按读取顺序排列的页。
逐页调用 read(当前状态, 页)，它负责扣费并合并。返回 None 表示冲突，立即返回
conflict，不再评估。否则使用新状态再次 assess，建议明确时立即返回。
计划为空或读完仍无定论返回 inspect。回调异常直接传播，不修改输入。

提示：像 Go 的分页迭代一样，记清下一轮使用的是哪一份状态。
复盘：如果提前并发读取所有页，会怎样改变实际账单？
"""

from collections.abc import Callable
from fractions import Fraction
from unittest.mock import Mock, call

from .archive_review import PAGES, Page, Possibilities
from .partial_logs import Review

HOOK = "inspect_history"


def solve(initial: Possibilities, assess: Callable[[Possibilities], tuple[Review, dict[str, int]]],
          choose: Callable[[dict[str, int]], tuple[Page, ...]],
          read: Callable[[Possibilities, Page], Possibilities | None]) -> str:
    raise NotImplementedError("TODO LAB-192")


def check():
    before = {"r1": (frozenset(), frozenset({"mirror"}))}
    after = {"r1": (frozenset(),)}
    widths = {"r1": 3}
    unclear = Review(Fraction(-1), Fraction(2), "inspect"), widths
    done = Review(Fraction(-1), Fraction(-1), "keep"), {"r1": 0}
    unused = Mock(side_effect=AssertionError)
    assert solve(before, Mock(return_value=done), unused, unused) == "keep"
    switch = Review(Fraction(2), Fraction(2), "switch"), {"r1": 0}
    assert solve(before, Mock(return_value=switch), unused, unused) == "switch"
    assert solve(before, Mock(return_value=unclear), lambda _: (), unused) == "inspect"
    pages = PAGES[:2]
    online = {"r1": (frozenset({"mirror"}),)}
    once = Mock(side_effect=[online])
    assert solve(before, Mock(side_effect=[unclear, switch]), lambda _: pages, once) == "switch"
    once.assert_called_once_with(before, pages[0])
    flow = Mock()
    flow.assess.side_effect = [unclear, done]
    flow.choose.return_value = pages
    flow.read.return_value = after
    assert solve(before, flow.assess, flow.choose, flow.read) == "keep"
    assert flow.mock_calls == [call.assess(before), call.choose(widths),
                               call.read(before, pages[0]), call.assess(after)]
    assess = Mock(side_effect=[unclear, unclear])
    read = Mock(side_effect=[after, None])
    assert solve(before, assess, lambda _: pages, read) == "conflict"
    assert read.call_args_list == [call(before, pages[0]), call(after, pages[1])]
    assert solve(before, Mock(return_value=unclear), lambda _: pages, lambda s, p: s) == "inspect"
