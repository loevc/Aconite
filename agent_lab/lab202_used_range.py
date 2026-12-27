"""LAB-202 从取整百分比反推已用空间。

假设容量 capacity 和实际用量均以整数 MiB 表示。用量介于 0 和容量之间，含端点。
工具把 100 × 用量 / 容量 四舍五入到整数百分比，恰好一半向上取。
返回能显示 percent 的所有用量的最紧闭区间 (最小值, 最大值)，无解返回 None。
若容量不是正整数或百分比不是 0..100 的整数，抛 ValueError，拒绝 bool。
要求精确整数运算，不能按容量逐个枚举。

提示：参考 Java BigDecimal 的 HALF_UP。先标清两侧哪个半整数边界能取到。
复盘：为什么 0% 和 100% 都不足以证明用量恰好落在物理边界？
"""

HOOK = "used_range"


def solve(capacity: int, percent: int) -> tuple[int, int] | None:
    raise NotImplementedError("TODO LAB-202")


def check():
    assert solve(1000, 42) == (415, 424)
    assert solve(1000, 100) == (995, 1000)
    assert solve(1000, 0) == (0, 4)
    assert solve(200, 1) == (1, 2)
    assert solve(3, 42) is None
    assert solve(3, 67) == (2, 2)
    assert solve(10**20, 50) == (495 * 10**17, 505 * 10**17 - 1)
    for size, value in ((0, 1), (-1, 1), (True, 0), (5, False), (5, 0.0), (5, -1), (5, 101)):
        try:
            solve(size, value)
        except ValueError:
            continue
        raise AssertionError("非法容量或百分比")
