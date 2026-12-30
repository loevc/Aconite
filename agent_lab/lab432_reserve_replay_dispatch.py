"""LAB-432 两个调度器读到同一快照，怎样只登记一次补派？

模拟同一回放任务的一次原子登记。current 和 pending 是登记时的权威版本
与完整待派发区间元组。ledger 只保存成功的请求，映射请求编号到
(预期版本, 原始区间元组)。request 为 (请求编号, 预期版本, 提议区间元组)。
区间是 (流名, 首位置, 末位置)。上游已规范化 pending，提议必须逐项匹配。

按优先级返回 (状态, 操作后版本, 操作后登记表)。每次返回新字典，不改输入。
1. 编号已登记，版本参数与区间都与记录相同返回 duplicate，否则返回 conflict。
   这是核对历史结果，不重新执行派发。
2. 新编号的预期版本与 current 不同，返回 stale。
3. 新编号版本正确，但提议为空或不完全等于 pending，返回 invalid。
4. 其余返回 reserved，登记原始请求参数，版本加一。
只有 reserved 改变版本和登记内容。失败请求不占用编号。

提示　类比 Java 在同一数据库事务中处理幂等键与乐观锁。想一想，
已成功的请求重试时看到的版本是多少？本题不连接数据库或发送消息。
复盘　登记后、实际派发前进程崩溃，还需要什么机制避免漏发？
"""

HOOK = "reserve_replay_dispatch"
Work = tuple[tuple[str, int, int], ...]
Ledger = dict[str, tuple[int, Work]]


def solve(current: int, pending: Work, ledger: Ledger,
          request: tuple[str, int, Work]) -> tuple[str, int, Ledger]:
    raise NotImplementedError("TODO LAB-432")


def check():
    work = (("a", 1, 3), ("b", 2, 4))
    ledger = {"old": (3, work)}
    for request, expected in (
        (("old", 3, work), "duplicate"), (("old", 5, work), "conflict"),
        (("old", 3, work[::-1]), "conflict"), (("new", 4, ()), "stale"),
        (("new", 6, work), "stale"), (("new", 5, work[:1]), "invalid"),
        (("new", 5, work[::-1]), "invalid"), (("new", 5, work + work), "invalid"),
    ):
        result = solve(5, work, ledger, request)
        assert result == (expected, 5, {"old": (3, work)}) and result[2] is not ledger
    assert solve(5, (), ledger, ("new", 5, ())) == ("invalid", 5, ledger)
    request = ("new", 5, work)
    status, version, updated = solve(5, work, ledger, request)
    assert (status, version) == ("reserved", 6)
    assert updated == {"old": (3, work), "new": (5, work)}
    assert ledger == {"old": (3, work)}
    assert solve(version, (), updated, request) == ("duplicate", 6, updated)
    assert solve(version, (), updated, ("rival", 5, work)) == ("stale", 6, updated)
