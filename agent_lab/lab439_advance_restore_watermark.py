"""LAB-439 副本先写入回执，封账通知却有缺口，可查上界应该停在哪里？

closed 是两路都连续完成的最大序号，初始为 0。sealed 表示主库已封账，
applied 表示副本已写入最终结果，包括未发布的明确标记。单独看到回执
不能证明前面的序号都已同步，过早推进会让 LAB-438 把延迟误判为未发布。

两路输入各自包含上次剩余区间和新通知。每个闭区间 (lo, hi) 满足
1 <= lo <= hi，可能乱序、重复、相邻、重叠或跨过旧上界。输入可信。
返回 (新上界, 剩余封账区间, 剩余写入区间)。从 closed 之后开始，
只有两路都覆盖的连续前缀才能推进上界，不能跨越任何一路的缺口。
两路分别保留新上界以后的所有已知位置，包括两路都完成但前面有缺口的
位置。各自输出按起点升序排列的元组，合并所有重叠或相邻区间。

位置可达 10**15。设两路共 n 段，目标时间 O(n log(n+1))，空间 O(n)。
不得逐序号展开。提示　类比 Go 消费者分别跟踪提交日志和本地应用进度。
如果一路领先，下一批只收到另一路的通知，还需要记住哪些区间？
复盘　若一个缺口长期不补齐，怎样限制缓存并让副本优先补齐关键缺口？
"""

HOOK = "advance_restore_watermark"
Ranges = tuple[tuple[int, int], ...]


def solve(closed: int, sealed: Ranges, applied: Ranges) -> tuple[int, Ranges, Ranges]:
    raise NotImplementedError("TODO LAB-439")


def check():
    assert solve(0, (), ()) == (0, (), ())
    assert solve(7, ((1, 7),), ((2, 5),)) == (7, (), ())
    assert solve(0, ((2, 4), (1, 1)), ()) == (0, ((1, 4),), ())
    assert solve(3, (), ((7, 9), (2, 5), (8, 10))) == (3, (), ((4, 5), (7, 10)))
    sealed = ((11, 12), (7, 8), (1, 6), (7, 8), (12, 13))
    applied = ((10, 13), (4, 5), (3, 4), (8, 9))
    first = solve(3, sealed, applied)
    assert first == (5, ((6, 8), (11, 13)), ((8, 13),))
    bound, left, right = first
    second = solve(bound, left, right + ((6, 7),))
    assert second == (8, ((11, 13),), ((9, 13),))
    bound, left, right = second
    assert solve(bound, left + ((9, 10),), right) == (13, (), ())
    n = 10**15
    assert solve(0, ((1, n),), ((1, n - 1),)) == (n - 1, ((n, n),), ())
