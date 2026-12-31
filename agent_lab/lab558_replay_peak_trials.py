"""LAB-558 搜索中断后，怎样复用已完成的试算并发现执行路径偏移？

search 是同步只读搜索器，调用 search(trial) 会返回建议元组或
表示无解的 None，且原样传播 trial 的异常。trial 的两个参数分别
是复查和保留编号的 frozenset，结果是冲突链元组或表示可行的 None。
单练无需完成 LAB-557。

revision 标识本次证明、搜索规则和初始要求的版本，saved_revision
是可信记录的版本。history 按顺序记录上次中断前的全部逻辑查询
及结果，包括重复查询。返回一个可传给计次器的搜索器。版本不同
在构造时立即抛出 ReplayMismatch。构造时不得启动搜索。

每次调用返回的搜索器时，从头运行一次 search。历史未用尽时逐条
比对参数，匹配就回放对应结果，不调用传入的 live。参数不符或
搜索正常结束却有历史剩余，抛出 ReplayMismatch。历史耗尽后所有
查询交给 live，即使之前查过也要转交。正常返回原建议，外部异常
原样传播。各次调用独立，不得修改记录或复制整个历史。

提示　类比 Go 中按偏移量消费日志，游标的生命周期应与一次执行
一致。复盘　为什么按参数查缓存无法发现搜索器交换了两次查询？
"""

from collections.abc import Callable

HOOK = "replay_peak_trials"
Ids = frozenset[int]
Chain = tuple[int, ...] | None
Trial = Callable[[Ids, Ids], Chain]
Search = Callable[[Trial], tuple[tuple[str, int], ...] | None]
Record = tuple[Ids, Ids, Chain]


class ReplayMismatch(ValueError):
    """记录与本次搜索不一致。"""


def solve(search: Search, revision: str, saved_revision: str, history: tuple[Record, ...]) -> Search:
    raise NotImplementedError("TODO LAB-558")


def check():
    a, b = frozenset({1}), frozenset({2})
    history = ((a, b, (1, 2)), (b, a, None), (a, b, (1, 2)))
    calls = []

    def search(trial):
        calls.append("start")
        for r, k, answer in history:
            assert trial(r, k) == answer
        assert trial(b, a) is None
        return ()

    def live(r, k):
        calls.append((r, k))
        return None

    def mismatch(action):
        try:
            action()
        except ReplayMismatch:
            return
        raise AssertionError("未识别回放偏移")

    mismatch(lambda: solve(search, "v2", "v1", ()))
    resume = solve(search, "v1", "v1", history)
    assert not calls
    for _ in range(2):
        assert resume(live) == ()
        assert calls == ["start", (b, a)]
        calls.clear()
    mismatch(lambda: solve(lambda t: t(b, a), "v", "v", history)(live))
    mismatch(lambda: solve(lambda t: None, "v", "v", history)(live))

    def drift(trial):
        assert trial(a, b) == (1, 2)
        trial(a, b)
        return None

    mismatch(lambda: solve(drift, "v", "v", history)(live))
    advice = (("keep", 2),)
    assert solve(lambda t: advice if t(a, b) else None, "v", "v", history[:1])(live) == advice
    assert not calls
    assert solve(lambda t: t(b, a), "v", "v", ())(live) is None
    assert calls == [(b, a)]
    error = TimeoutError("试算中断")

    def fail(*args):
        raise error

    for planner, records in ((fail, history), (search, history)):
        try:
            solve(planner, "v", "v", records)(fail)
        except TimeoutError as exc:
            assert exc is error
        else:
            raise AssertionError("搜索或试算异常应原样传播")
