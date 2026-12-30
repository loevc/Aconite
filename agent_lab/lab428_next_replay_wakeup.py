"""LAB-428 没有新消息时，回放调度器最早何时需要醒来？

spans 是 (流名, 首位置, 末位置) 元组，每条参与流一段，位置两端包含。
attempts 给出各流当前尝试编号。receipts 每行为 (流名, 尝试编号, 首, 末)，
表示已完成。leases 每行另有第五项到期时刻 expires，仅在 t < expires 时
阻止补派。所有区间合法且位于对应计划内，允许乱序、重叠、重复。
仅当前尝试有效，其他尝试的回执与租约都忽略。

假设不再收到新消息。返回最小整数时刻 t >= now，使任一流至少有一个
位置未完成且不受任何有效租约覆盖。现在就能派发则返回 now。所有位置
均完成或计划为空返回 None。新回执到达时，调用方会重新计算定时器。

位置与时间可达 10**15。共 n 条输入记录，要求 O(n log(n+1)) 时间，
不能逐位置或逐时刻模拟，也不能反复调用 LAB-427。不要修改输入。
提示　类比 Go 的定时任务。沿位置轴观察哪些边界会改变覆盖关系。
重叠租约中，哪一份决定该段何时释放？已完成区间还需要定时器吗？
"""

HOOK = "next_replay_wakeup"
Span = tuple[str, int, int]
Receipt = tuple[str, int, int, int]
Lease = tuple[str, int, int, int, int]


def solve(spans: tuple[Span, ...], attempts: dict[str, int], receipts: tuple[Receipt, ...],
          leases: tuple[Lease, ...], now: int) -> int | None:
    raise NotImplementedError("TODO LAB-428")


def check():
    n = 10**15
    spans = (("a", 1, n), ("b", 4, 4))
    attempts = {"a": 2, "b": 1}
    done = (("a", 2, 1, 2), ("b", 1, 4, 4), ("a", 1, 3, n))
    leases = (("a", 2, 3, n, 12), ("a", 2, 3, 5, 20),
              ("a", 2, 5, n, 16), ("a", 1, 1, n, n))
    assert solve((), {}, (), (), 0) is None
    assert solve(spans, attempts, done, (), 7) == 7
    assert solve(spans, attempts, done, leases, 10) == 16
    assert solve(spans, attempts, done, leases[::-1] * 2, 16) == 16
    assert solve(spans, attempts, done, leases, 21) == 21
    assert solve(spans, attempts, done[:1], leases + (("b", 1, 4, 4, 14),), 10) == 14
    assert solve(spans, attempts, (*done, ("a", 2, 6, n)), leases, 10) == 20
    assert solve(spans, attempts, (*done, ("a", 2, 3, n)), leases, 10) is None
    assert solve(spans, attempts, done, (("a", 2, 3, n, n),), 10) == n
