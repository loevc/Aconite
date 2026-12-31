"""LAB-596 两个恢复任务同时对账，如何避免旧建议覆盖新进度？

read() 原子读取 (版本号, 当前意图或 None, 回执元组)。版本号
随每次写入严格增加。target 是本任务绑定的 (幂等键, 查询下标)，
同一下标可以出现不同键。每轮先读一次，意图与 target 不完全
相等就返回 "retired"，不得接管新任务。否则调用一次可信的
decide(当前意图, 回执元组)，得到 (建议, 可用预算, 回执或 None)。
预算由日志推导，不单独写入。单练提供回调，无需完成 LAB-595。

wait 直接返回 "wait"。append、clear、retry 都要调用一次
cas(本轮版本号, target, 建议, 回执或 None)。这个内存回调仅在
版本与意图均匹配时原子提交并返回 True。append 同时追加回执和
清理意图，clear 只清理意图，retry 只将原键放入重试队列。
成功返回对应建议字符串。不得自行重发、写日志或扣减预算。

cas 返回 False 表示本次未写入。若还有轮次，重新读取并对账，
即使意图相同也不能复用旧建议。最多 rounds 轮，用尽返回
"contended"。rounds 为非负整数，零轮不调用任何回调。所有
回调异常原样传播，尤其写入超时可能已提交，不能当成 False。
除回调外时间 O(rounds)，额外空间 O(1)。全部操作离线模拟。

提示　类比 Go 的 CompareAndSwap。把读到的版本和据此产生的
建议放在同一轮。复盘　为何幂等键仍然相同，建议却可能从
append 变成 clear？
"""

from collections.abc import Callable

HOOK = "commit_quote_recovery"
Intent = tuple[str, int]
Receipt = tuple[int, int | None]
Journal = tuple[Receipt, ...]


def solve(
    target: Intent, rounds: int, read: Callable[[], tuple[int, Intent | None, Journal]],
    decide: Callable[[Intent, Journal], tuple[str, int, Receipt | None]],
    cas: Callable[[int, Intent, str, Receipt | None], bool],
) -> str:
    raise NotImplementedError("TODO LAB-596")


def check():
    key = ("job-7", 4)
    before = ((2, 7),)
    after = (*before, (4, None))
    start = (8, key, before)
    append = (8, key, "append", (4, None))

    def run(snapshots, actions, outcomes, expected, writes, rounds=3):
        events = []
        reads, plans, results = map(iter, (snapshots, actions, outcomes))

        def read():
            events.append("read")
            return next(reads)

        def decide(intent, journal):
            events.append((intent, journal))
            action = next(plans)
            return action, 1, (4, None) if action == "append" else None

        def cas(*args):
            events.append(args)
            result = next(results)
            if isinstance(result, Exception):
                raise result
            return result

        try:
            result = solve(key, rounds, read, decide, cas)
        except TimeoutError as exc:
            assert exc is expected
        else:
            assert result == expected
        trace = []
        for i, (_, intent, journal) in enumerate(snapshots):
            trace.append("read")
            if intent == key:
                trace.append((key, journal))
            if i < len(writes):
                trace.append(writes[i])
        assert events == trace

    run([], [], [], "contended", [], 0)
    run([(9, None, after)], [], [], "retired", [])
    run([start], ["wait"], [], "wait", [])
    run([start], ["retry"], [True], "retry", [(8, key, "retry", None)])
    run([start], ["append"], [True], "append", [append])
    run([start], ["append"], [False], "contended", [append], 1)
    run([start, (9, ("job-8", 4), before)], ["append"], [False], "retired", [append])
    run([start, (11, key, after)], ["append", "clear"], [False, True],
        "clear", [append, (11, key, "clear", None)])
    timeout = TimeoutError("提交结果未知")
    run([start], ["append"], [timeout], timeout, [append])
