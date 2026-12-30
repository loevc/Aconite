"""LAB-500 诊断超支时账单刚好修订，如何避免在旧区间上解释新明细？

编排一次只读诊断。attempts 为正整数，包含首次尝试。每轮先调用
summary() 得到 (账单版本, 一次性汇总流)，再调用 find(汇总, 2, 4)
定位连续 2 至 4 批的最大超支。若返回 None，立即返回 None。
否则得到 span=(起始批, 结束批, 净超支)，两端包含。

调用 load(起始批, 结束批) 得到 (账单版本, 一次性区间明细流)。
版本不同就丢弃本轮，不消费明细，从 summary 重新开始。用尽次数仍
不一致则抛 RuntimeError。版本相同代表同一不可变快照。

依次调用 attribute(span, 完整汇总, 区间明细, 1)，得到 (榜单,
榜外超支, 节省额)，再调用 probe(榜单首项, 区间明细) 得到换榜记录。
各回调都可能读尽输入。返回 (版本, span, 归因三元组, 换榜记录)。
仅重试版本不一致，回调异常原样传播。无需完成 LAB-497 至 499。

提示　类比 Go 中两次只读查询各带修订号。哪些数据要在本轮内
重放，哪些必须跨轮丢弃？复盘　若版本不同但总额相同，榜首会变吗？
"""

from collections.abc import Callable

HOOK = "diagnose_receipt_cost"


def solve(summary: Callable, load: Callable, find: Callable, attribute: Callable,
          probe: Callable, attempts: int) -> tuple | None:
    raise NotImplementedError("TODO LAB-500")


def check():
    from unittest.mock import Mock

    rows = ((5, 1, 12, 10), (6, 1, 13, 10))
    details = ((5, 7, 1, 12, 10), (6, 7, 1, 13, 10))
    span = (5, 6, 5)
    report = (((7, 1, 5),), 0, 0)

    def stale():
        raise AssertionError("不能消费旧轮明细")
        yield

    def find(data, low, high):
        assert (low, high) == (2, 4)
        assert tuple(data) == rows
        return span

    def attribute(target, data, items, k):
        assert (target, tuple(data), tuple(items), k) == (span, rows, details, 1)
        return report

    def probe(leader, items):
        assert leader == (7, 1, 5) and tuple(items) == details
        return ()

    summary = Mock(side_effect=[(8, iter(rows)), (9, iter(rows))])
    load = Mock(side_effect=[(9, stale()), (9, iter(details))])
    assert solve(summary, load, find, attribute, probe, 2) == (9, span, report, ())
    assert summary.call_count == load.call_count == 2
    load.assert_called_with(5, 6)
    summary = Mock(side_effect=lambda: (9, iter(rows)))
    load = Mock(return_value=(10, stale()))
    assert solve(summary, load, lambda *_: None, attribute, probe, 1) is None
    load.assert_not_called()
    try:
        solve(summary, load, find, attribute, probe, 2)
    except NotImplementedError:
        raise
    except RuntimeError:
        assert load.call_count == 2
    else:
        raise AssertionError("版本持续变化应终止")
    failure = ValueError("明细对账失败")
    broken = Mock(side_effect=failure)
    try:
        solve(summary, lambda *_: (9, iter(details)), find, broken, probe, 3)
    except ValueError as exc:
        assert exc is failure and broken.call_count == 1
    else:
        raise AssertionError("不能吞掉对账异常")
