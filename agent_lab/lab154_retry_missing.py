"""LAB-154 · 只重取上轮仍然缺失的包。

wanted 是非空、升序、无重复的序号元组。limit 为正整数，含首轮。
每轮先 fetch(当前缺口)，得到本轮的 (迟到原包, 档案回包)，再把这两组
原样分别传给 reconcile。它负责保存历史，返回截至本轮的累计 Settlement。
若已补齐、缺口没有缩小或轮数耗尽，立即返回最后一次结算。否则仅以
本轮 missing 继续。回调保证新缺口是上一轮缺口的子集，异常直接传播。
不得再次累加费用。即使两组包都为空，也必须结算这一轮。
提示　类似 Go 的分页拉取，既要限制请求次数，也要检查游标是否前进。
复盘　迟到原包也能缩小缺口，为什么不能用费用增加判断是否有进展？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .multiplex import Packet, Settlement

HOOK = "retry_missing"
Packets = tuple[Packet, ...]
Fetch = Callable[[tuple[int, ...]], tuple[Packets, Packets]]
Reconcile = Callable[[Packets, Packets], Settlement]


def solve(wanted: tuple[int, ...], limit: int, fetch: Fetch, reconcile: Reconcile) -> Settlement:
    raise NotImplementedError("TODO LAB-154")


def check():
    a, b, c = (Packet("x", i, "data", str(i)) for i in (2, 5, 9))
    one = Settlement(1, 0, (5, 9), ())
    two = Settlement(1, 0, (9,), ())
    done = Settlement(2, 0, (), (a, b, c))
    batches = (((), (a,)), ((b,), ()), ((), (c,)))
    for limit, responses in ((1, (one,)), (2, (one, two)), (5, (one, two, done))):
        trace = Mock()
        trace.fetch.side_effect = batches
        trace.reconcile.side_effect = responses
        assert solve((2, 5, 9), limit, trace.fetch, trace.reconcile) == responses[-1]
        expected = [call.fetch((2, 5, 9)), call.reconcile((), (a,)),
                    call.fetch((5, 9)), call.reconcile((b,), ()),
                    call.fetch((9,)), call.reconcile((), (c,))]
        assert trace.mock_calls == expected[:2 * len(responses)]
    fetch = Mock(return_value=((), ()))
    stalled = Settlement(0, 0, (5,), ())
    assert solve((5,), 4, fetch, Mock(return_value=stalled)) == stalled
    fetch.assert_called_once_with((5,))
    try:
        solve((2,), 3, Mock(return_value=((), (a,))), Mock(side_effect=ValueError("冲突")))
    except ValueError:
        return
    raise AssertionError("冲突应中止本次恢复")
