"""LAB-557 试算次数用完，Agent 能断言没有可行建议吗？

search 是已绑定要求和评分规则的同步搜索器。调用 search(trial)
一次，它通过 trial(review, keep) 试算，找到建议返回撤回要求元组
（空元组表示无需调整），确认无解返回 None。搜索器会原样传播
trial 的异常。单练使用脚本搜索器，无需完成 LAB-556。

trial 代理确定性的 explain。参数为两个可能重叠的非负编号冻结集合，
分别表示复查与保留。explain 返回冲突链元组或表示可行的 None。
只在本次搜索内按有序参数对缓存，包括 None。budget 是非负整数，
只限制实际 explain 调用次数。余额为零仍允许命中缓存，首次超额
请求须在调用 explain 之前中断搜索。零预算也要启动搜索。

返回 (状态, 建议, 实际调用次数)。有建议为 "found"，确认无解为
"infeasible"，超额中断为 "exhausted"。后两者建议均为 None。
除自身的中断信号外，所有异常原样传播，包括外部 TimeoutError。
只做试算，不执行建议。

提示　类比 Java 中为接口加代理，区分缓存未命中与缓存值为空。
复盘　为什么最后一次额度刚好用完时还不能确定状态？为什么不能
在不同证明之间共用这份缓存？
"""

from collections.abc import Callable

HOOK = "meter_peak_trials"
Ids = frozenset[int]
Trial = Callable[[Ids, Ids], tuple[int, ...] | None]
Advice = tuple[tuple[str, int], ...]


def solve(
    search: Callable[[Trial], Advice | None], explain: Trial, budget: int,
) -> tuple[str, Advice | None, int]:
    raise NotImplementedError("TODO LAB-557")


def check():
    a, b = frozenset({1}), frozenset({2})
    calls = []
    starts = []

    def explain(r, k):
        calls.append((r, k))
        return (1, 2) if r == a else None

    def search(trial):
        starts.append(True)
        assert trial(a, b) == (1, 2)
        assert trial(frozenset([1]), b) == (1, 2)
        assert trial(b, a) is None
        assert trial(b, a) is None
        return (("keep", 2),)

    for budget in (0, 1, 2):
        calls.clear()
        starts.clear()
        result = solve(search, explain, budget)
        assert starts == [True] and calls == [(a, b), (b, a)][:budget]
        expected = ("found", (("keep", 2),), 2) if budget == 2 else ("exhausted", None, budget)
        assert result == expected

    assert solve(lambda trial: (), explain, 0) == ("found", (), 0)
    assert solve(lambda trial: None, explain, 0) == ("infeasible", None, 0)

    def blocked(trial):
        assert trial(a, b) == (1, 2)
        assert trial(a, b) == (1, 2)
        return None

    calls.clear()
    assert solve(blocked, explain, 1) == ("infeasible", None, 1)
    assert calls == [(a, b)]
    error = TimeoutError("上游超时")

    def fail(*args):
        raise error

    for planner, oracle in ((fail, explain), (search, fail)):
        try:
            solve(planner, oracle, 1)
        except TimeoutError as exc:
            assert exc is error
        else:
            raise AssertionError("外部超时必须原样传播")
