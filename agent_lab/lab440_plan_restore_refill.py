"""LAB-440 远处通知不断涌入，怎样在有限缓存和补取预算下推进查询？

closed、sealed、applied 是 LAB-439 返回的上界和两路剩余闭区间。
每路已按起点升序排列，内部互不重叠也不相邻。仅缓存 closed 之后的
width 个序号，越界部分丢弃，后续可从可靠历史重新获取。width 和 budget
均为非负整数。输入可信。远处的进度若挤掉近期通知，查询可能一直等不到结果。

返回四个区间元组 (保留封账, 保留写入, 补取封账, 补取写入)。
前两项是两路缓存与窗口的交集，即使预算为零也要保留。后两项是请求计划，
尚未写入缓存。每路每补一个缺失序号花费 1，两路都缺则花费 2。
在窗口内选择从 closed + 1 开始、总花费不超过 budget 的最长连续前缀，
只请求该前缀内各路缺少的部分。若下一位置无法补齐，剩余预算留到下轮。
每项按起点升序排列，相邻区间合并。不得逐序号展开或修改输入。

位置、窗口和预算可达 10**15。提示　类比 Go 服务对两个订阅源施加背压。
在两路覆盖情况都不变的一段里，怎样一次算出可负担的长度？
复盘　若每轮预算只有 1 而首位置两路都缺，如何让系统最终取得进展？
"""

HOOK = "plan_restore_refill"
Ranges = tuple[tuple[int, int], ...]


def solve(closed: int, sealed: Ranges, applied: Ranges, width: int,
          budget: int) -> tuple[Ranges, Ranges, Ranges, Ranges]:
    raise NotImplementedError("TODO LAB-440")


def check():
    sealed = ((12, 13), (16, 20), (25, 25))
    applied = ((11, 12), (15, 17))
    kept = (((12, 13), (16, 17)), applied)
    assert solve(10, sealed, applied, 0, 9) == ((), (), (), ())
    assert solve(10, sealed, applied, 7, 0) == (*kept, (), ())
    assert solve(10, sealed, applied, 7, 1) == (*kept, ((11, 11),), ())
    assert solve(10, sealed, applied, 7, 3) == (*kept, ((11, 11),), ((13, 13),))
    assert solve(10, sealed, applied, 7, 4) == (*kept, ((11, 11), (14, 14)), ((13, 14),))
    assert solve(10, sealed, applied, 7, 9) == (*kept, ((11, 11), (14, 15)), ((13, 14),))
    assert solve(0, (), (), 5, 1) == ((), (), (), ())
    n = 10**15
    half = ((1, n // 2),)
    assert solve(0, (), (), n, n) == ((), (), half, half)
    assert solve(0, ((1, n),), (), n, n) == (((1, n),), (), (), ((1, n),))
