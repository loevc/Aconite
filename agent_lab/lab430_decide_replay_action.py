"""LAB-430 定时器触发时，如何决定本轮的下一步？

调度器刚被唤醒。now 为当前时刻，status 为整轮回执检查结果，
pending 是已经规范化的待补派区间元组，wake 是按最新租约和回执
算出的下一次可派发时刻，全部完成时为 None。三个结果可能来自不同
快照。只返回 (行动, 参数元组)，不要实际执行操作。

按优先级判断，所有未注明参数的行动都返回空元组作为第二项。
1. status 为 invalid 或不属于 sealed、wait 时返回 halt。
2. sealed 仅在 pending 为空且 wake 为 None 时返回 commit。
3. wait 且 pending 非空时，仅在 wake 等于 now 时返回 dispatch，
   参数为原 pending 元组。
4. wait 且 pending 为空时，仅在 wake 严格晚于 now 时返回 arm，
   参数为 (wake,)。
5. 其余组合均返回 refresh，重新读取状态。时刻 0 合法。

本题可独立完成。提示　类比 Go 的 select 从定时器通道收到消息后，
锁内重新检查状态。画一张表区分等待回执、租约到期和已完成三种情况。
复盘　若三份结果碰巧一致，能否据此保证它们来自同一个版本？
"""

HOOK = "decide_replay_action"
Span = tuple[str, int, int]


def solve(now: int, status: str, pending: tuple[Span, ...],
          wake: int | None) -> tuple[str, tuple[Span, ...] | tuple[int]]:
    raise NotImplementedError("TODO LAB-430")


def check():
    work = (("a", 1, 2), ("b", 4, 9))
    assert solve(0, "wait", work, 0) == ("dispatch", work)
    assert solve(7, "wait", (), 8) == ("arm", (8,))
    assert solve(7, "sealed", (), None) == ("commit", ())
    for status in ("invalid", "unexpected"):
        assert solve(7, status, work, 7) == ("halt", ())
    for status, pending, wake in (
        ("sealed", work, None), ("sealed", (), 7), ("sealed", work, 7),
        ("wait", (), None), ("wait", (), 7), ("wait", (), 6),
        ("wait", work, 6), ("wait", work, 8), ("wait", work, None),
    ):
        assert solve(7, status, pending, wake) == ("refresh", ())
