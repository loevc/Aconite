"""LAB-203 占用率下降，已用空间也一定减少了吗？

before、after 分别是两轮实际已用 MiB 的合法整数闭区间。各自取值相互独立，
卷可扩容，允许增删数据。返回 Change，low 和 high 是本次减上次的最紧有符号界。
所有情况都严格增加才报 up，都严格减少才报 down，只可能相等报 flat，
其他情况（包括某端点为零且另一端非零）一律报 uncertain。不要枚举整个区间。

提示：像估算 Go 服务的内存增量一样，分别构造最乐观和最悲观的两次测量组合。
复盘：即使能证明已用空间减少，能把原因直接写成“清理日志成功”吗？
"""

from .disk_followup import Change

HOOK = "usage_change"


def solve(before: tuple[int, int], after: tuple[int, int]) -> Change:
    raise NotImplementedError("TODO LAB-203")


def check():
    assert solve((995, 1000), (415, 424)) == Change("down", -585, -571)
    assert solve((995, 1000), (1245, 1274)) == Change("up", 245, 279)
    assert solve((1, 3), (3, 7)) == Change("uncertain", 0, 6)
    assert solve((3, 7), (1, 3)) == Change("uncertain", -6, 0)
    assert solve((8, 8), (8, 8)) == Change("flat", 0, 0)
    assert solve((1, 3), (1, 3)) == Change("uncertain", -2, 2)
    assert solve((0, 10**18), (1, 2)) == Change("uncertain", 1 - 10**18, 2)
