"""LAB-427 回放尚未完成，哪些区间现在需要补派？

spans 是本轮计划，每条参与流至多一段 (流名, 首位置, 末位置)。
attempts 给出当前尝试编号。receipts 每行为 (流名, 尝试编号, 首, 末)，
表示已完成。leases 每行另有第五项 expires，表示派发租约的到期时刻。
所有记录属于同一轮，流名已登记，区间两端包含且均在计划内。允许乱序、
重复、重叠。上游已排除未来尝试。旧尝试的回执和租约都忽略。

当前尝试中，已完成的位置不再派发。只要还有一份租约满足 now < expires，
该位置也暂不派发。到期时刻立即失效，派发不改变尝试编号。返回所有剩余
位置组成的极大连续区间元组，元素形如 (流名, 首, 末)，按流名再按首位置
升序。无可派发工作返回 ()，不修改输入，不实际执行任务。

位置可达 10**15，禁止逐条展开。输入共 n 行，目标时间 O(n log(n+1))。
提示　类比 Go 消费者的可见性超时，画出同一条流上已完成和仍在处理的区间。
复盘　为什么调度器返回空元组时，LAB-426 仍可能返回 wait？
"""

HOOK = "pending_replay_spans"
Span = tuple[str, int, int]
Receipt = tuple[str, int, int, int]
Lease = tuple[str, int, int, int, int]


def solve(spans: tuple[Span, ...], attempts: dict[str, int], receipts: tuple[Receipt, ...],
          leases: tuple[Lease, ...], now: int) -> tuple[Span, ...]:
    raise NotImplementedError("TODO LAB-427")


def check():
    n = 10**15
    spans = (("z", 3, n), ("a", 1, 10))
    attempts = {"a": 2, "z": 1}
    done = (("a", 2, 3, 4), ("a", 1, 1, 10), ("z", 1, 4, n - 1))
    leases = (("a", 2, 7, 9, 10), ("a", 2, 4, 7, 11), ("a", 1, 1, 10, 99),
              ("z", 1, n, n, 10))
    assert solve((), {}, (), (), 0) == ()
    assert solve(spans, attempts, (), (), 0) == spans[::-1]
    assert solve(spans, attempts, done, leases, 9) == (("a", 1, 2), ("a", 10, 10), ("z", 3, 3))
    expected = (("a", 1, 2), ("a", 8, 10), ("z", 3, 3), ("z", n, n))
    assert solve(spans, attempts, done * 2, leases[::-1] * 2, 10) == expected
    assert solve(spans, attempts, done, leases, 11) == (
        ("a", 1, 2), ("a", 5, 10), ("z", 3, 3), ("z", n, n))
    assert solve((("a", 1, 10),), {"a": 2}, (("a", 2, 1, 3),), (("a", 2, 4, 10, 2),), 1) == ()
