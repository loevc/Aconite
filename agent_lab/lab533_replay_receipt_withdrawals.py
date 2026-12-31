"""LAB-533 撤回连接两组的响应后，怎样用只支持新增的计票器还原历史？

rows 是原始响应元组，每项为 (支持假设, 来源集合或 None)，按下标
区分内容相同的响应。withdrawals 是按时间排列的有效下标元组。
首次撤回才移除对应响应，重复撤回也要留一个统计点。输入均不可改。

track 接收响应流，每读一项就产出当前 (支持组数, 反对组数, 冲突组数)。
它按共享来源的传递关系合并响应，组内意见不一致计冲突，来源为
None 的响应不计票。统计只取决于当前响应集合，空集为 (0, 0, 0)。
单练自带模拟计票器，无需完成 LAB-532。

返回统计元组，依次包含撤回前、每次撤回后的统计。只调用一次
track，包括空输入。为便于审计，先送入最终仍保留的响应（原顺序），
再按首次撤回时间从晚到早补回其余响应。每条原始响应恰好送一次。
除计票器开销外按输入总长度线性处理。

提示　类比 Go 日志回放，从最终快照反向走。复盘　逆序遇到一条
重复撤回时，为什么不能立刻把它对应的响应加回去？
"""

from collections.abc import Callable, Iterable, Iterator

HOOK = "replay_receipt_withdrawals"
Row = tuple[bool, frozenset[str] | None]
Counts = tuple[int, int, int]


def solve(
    rows: tuple[Row, ...], withdrawals: tuple[int, ...],
    track: Callable[[Iterable[Row]], Iterator[Counts]],
) -> tuple[Counts, ...]:
    raise NotImplementedError("TODO LAB-533")


def check():
    zero, yes, no = (0, 0, 0), (1, 0, 0), (0, 1, 0)
    split, clash = (1, 1, 0), (0, 0, 1)
    a, b = (True, frozenset({"a"})), (False, frozenset({"b"}))
    bridge, missing = (True, frozenset({"a", "b"})), (False, None)

    def run(rows, drops, order, timeline, expected):
        calls = []

        def track(stream):
            calls.append(tuple(stream))
            return iter(timeline)

        assert solve(rows, drops, track) == expected
        assert calls == [order]

    run((), (), (), (), (zero,))
    run((a, b), (), (a, b), (yes, split), (split,))
    run((a, b, bridge, missing), (2, 0, 2), (b, missing, a, bridge),
        (no, no, split, clash), (clash, split, no, no))
    run((a, a, b), (1, 2, 0), (a, b, a), (yes, split, split), (split, split, yes, zero))
    run((missing,), (0, 0), (missing,), (zero,), (zero, zero, zero))
