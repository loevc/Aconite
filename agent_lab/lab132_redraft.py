"""LAB-132 · 让模型按审核意见修订对比报告。

limit 是允许调用 propose 的最大次数，非负。首次传 None，此后只传上次
inspect 的原始问题码。每次获得 Draft 后若与本轮任务之前任一草稿相等，
立刻返回 None，不重复审核。否则调用 inspect 一次，得到 ok 就原样返回
本稿。其他问题码均可重试，次数用尽返回 None。不得自行改写草稿。
提示　类比 Go 的重试循环，重复检测需要考虑 A、B、A 这种非相邻重复。
复盘　为什么同一个问题码连续出现，不一定意味着草稿没有改进？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .comparison import Draft

HOOK = "redraft"


def solve(limit: int, propose: Callable[[str | None], Draft],
          inspect: Callable[[Draft], str]) -> Draft | None:
    raise NotImplementedError("TODO LAB-132")


def check():
    a, b, c = (Draft((1, 2), "points", n) for n in (1, 2, 3))
    copy = Draft((1, 2), "points", 1)
    for limit, drafts, codes, expected in (
        (0, (), (), None), (3, (a,), ("ok",), a),
        (3, (a, b, c), ("amount", "amount", "ok"), c),
        (2, (a, b), ("cause", "refs"), None),
        (5, (a, b, copy), ("amount", "refs"), None),
        (3, (a, copy), ("cause",), None),
    ):
        trace = Mock()
        trace.propose.side_effect = drafts
        trace.inspect.side_effect = codes
        assert solve(limit, trace.propose, trace.inspect) == expected
        calls = []
        for i, draft in enumerate(drafts):
            calls.append(call.propose(codes[i - 1] if i else None))
            if i < len(codes):
                calls.append(call.inspect(draft))
        assert trace.mock_calls == calls, f"检查提议和审核顺序 {calls}"
