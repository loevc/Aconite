"""LAB-569 多个分片都在等重试，能把每个可放行时段都用一次吗？

originals 和 retries 是当前窗口内的初始请求与已获准重试时间戳，
均为非递减整数毫秒元组，允许重复。窗口为 (t - window, t]。
now 是当前时刻，pending 是已就绪的非负待重试条数。window、
numerator、denominator 均为正整数。单练无需完成前题。

假设没有其他流量。从 now 起尽早安排，每一毫秒先处理全部过期
事件，再放行尽可能多的待重试请求。放行后的窗口内重试数不得
超过初始请求数乘以 numerator / denominator。若已超限，只能等待。
每次安排都会占用后续窗口额度，不得撤销。只做规划，不实际发送。

返回 (批次元组, 未安排条数)。每个批次为 (毫秒时刻, 正整数条数)，
时刻严格递增，同一毫秒合并为一批。没有初始请求后不会再有机会。
必须精确计算，时间 O(历史事件数 + 批次数)，除输出外额外空间
O(1)。时间戳、比例和待办数可达 10**30，不能逐毫秒或逐条试排。

提示　类比 Go 批处理调度，比较最晚一条初始请求与最早一条新重试
各自的过期时间。复盘　为什么把一次重试的所有候选时间分别分给
不同分片，可能违反比例限制？
"""

HOOK = "plan_peak_bursts"
Times = tuple[int, ...]


def solve(
    originals: Times, retries: Times, now: int, window: int,
    numerator: int, denominator: int, pending: int,
) -> tuple[tuple[tuple[int, int], ...], int]:
    raise NotImplementedError("TODO LAB-569")


def check():
    assert solve((), (), 0, 10, 1, 1, 4) == ((), 4)
    assert solve((1,), (), 1, 10, 1, 1, 0) == ((), 0)
    assert solve((2,), (2,), 10, 10, 1, 1, 2) == ((), 2)
    assert solve((5, 9), (3, 7), 11, 10, 1, 1, 2) == (((13, 1),), 1)
    assert solve((8, 8, 9, 9), (1, 4, 4), 10, 10, 1, 1, 6) == (
        ((10, 1), (11, 1), (14, 2)), 2,
    )
    assert solve((8, 8, 9, 9), (1, 4, 4), 10, 10, 1, 1, 3) == (
        ((10, 1), (11, 1), (14, 1)), 0,
    )
    assert solve((4, 6, 8), (1, 2, 3), 10, 10, 1, 2, 3) == (((13, 1),), 2)
    assert solve((2, 5, 8), (2, 6), 8, 10, 1, 1, 3) == (((8, 1),), 2)
    n = 10**30
    assert solve((0,), (), 0, n, n, 1, n) == (((0, n),), 0)
    assert solve((0,), (), 0, n, n - 1, n, n) == ((), n)
    assert solve((n,), (n - 1,), n, n, 1, 1, n) == (((2 * n - 1, 1),), n - 1)
