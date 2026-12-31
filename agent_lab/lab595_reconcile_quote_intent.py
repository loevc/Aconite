"""LAB-595 补查意图已落盘，进程却在保存回执前退出，该重发吗？

一个固定快照只有一个执行者。intent=(幂等键, 查询下标) 是尚未
清理的意图，发出前已预留一次预算。journal 是一次性本地回执流，
每项 (下标, 非负增量或无解 None)，可能已写入该意图的回执。
resume 接收完整回执元组，验证顺序、预算和单调性，返回
(状态元组, 剩余预算, 下一下标或 None)。它只按已写入的唯一回执
扣费。单练自带回放器，无需完成 LAB-594。所有操作只用内存。

先调用一次 resume 验证日志，异常原样传播。若意图下标已有回执，
返回 ("clear", 剩余预算, None)，不可再查。否则意图必须匹配
下一下标且有剩余预算，不符抛 ValueError，不可对账。

匹配后只调用一次 inspect(幂等键, 下标)。返回 (状态, 值)。
pending 表示处理中，unknown 表示无法确认，两者建议 "wait"。
absent 保证从未受理且不会迟到，建议 "retry"（沿用原键）。
这三种状态的值必须为 None。返回 (建议, 剩余预算减一, None)，
仍为意图保留名额。done 的值是精确增量或无解 None。将拟追加
的回执放到原日志末尾，再调用一次 resume 验证，成功才返回
("append", 新剩余预算, 拟追加回执)。未知状态或非法载荷抛
ValueError。只给建议，不实际重发或写入。除回调外时间和空间
均为 O(回执数+1)。

提示　类比 Java 事务发件箱。区分已提交、确定未受理与查不到
受理状态。复盘　为什么 done 携带 None 也能推进补查进度？
"""

from collections.abc import Callable, Iterable

HOOK = "reconcile_quote_intent"
Receipt = tuple[int, int | None]
Progress = tuple[tuple[str, ...], int, int | None]


def solve(
    intent: tuple[str, int], journal: Iterable[Receipt],
    resume: Callable[[tuple[Receipt, ...]], Progress],
    inspect: Callable[[str, int], tuple[str, int | None]],
) -> tuple[str, int, Receipt | None]:
    raise NotImplementedError("TODO LAB-595")


def check():
    before = ((2, 7),)
    after = (*before, (4, None))
    calls = []

    def resume(rows):
        calls.append(rows)
        if rows == before:
            return ("safe",) * 3 + ("unknown",) * 3, 2, 4
        if rows in (after, (*before, (4, 9))):
            return ("safe",) * 3 + ("unknown", "risk", "risk"), 1, 3
        if rows == (*after, (3, 8)):
            return ("safe",) * 3 + ("risk",) * 3, 0, None
        raise ValueError("回执冲突")

    def run(reply, expected, rows=before, index=4):
        calls.clear()
        key = ("job-7", index)

        def inspect(token, i):
            calls.append((token, i))
            return reply

        try:
            result = solve(key, iter(rows), resume, inspect)
        except ValueError:
            assert expected is None
        else:
            assert expected is not None and result == expected
        assert calls[0] == rows
        if rows != before or index != 4:
            assert calls == [rows]
        else:
            assert calls[:2] == [rows, key] and calls.count(key) == 1
            if reply[0] == "done" and expected is not None:
                assert calls == [rows, key, (*before, (4, reply[1]))]
            elif reply[0] != "done":
                assert len(calls) == 2

    run(("unknown", None), ("wait", 1, None))
    run(("pending", None), ("wait", 1, None))
    run(("absent", None), ("retry", 1, None))
    run(("done", None), ("append", 1, (4, None)))
    run(("done", 9), ("append", 1, (4, 9)))
    run(("done", 9), ("clear", 0, None), (*after, (3, 8)))
    run(("done", None), ("clear", 1, None), after)
    run(("done", 6), None)
    run(("pending", 0), None)
    run(("other", None), None)
    run(("absent", None), None, index=3)
    run(("unknown", None), None, ((2, 7), (4, 6)))
