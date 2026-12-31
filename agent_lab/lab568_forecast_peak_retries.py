"""LAB-568 暂缓的重试何时可以放行？错过第一次机会后还能再试吗？

originals、retries 分别是当前窗口内初始请求和已获准重试的毫秒
时间戳元组，各自非递减，可重复，均在 (now - window, now] 内。
旧请求可能已经到期，两组数量当前不一定满足比例。单练无需前题。

假设没有新流量。对每个整数毫秒 t >= now，独立试算能否再放行
一次重试。只计算 (t - window, t] 中的事件。已有重试数加一若
不超过初始请求数乘以 numerator / denominator，就允许放行。
试算不消耗额度，不发送请求。window 和比例的分子分母均为正整数。

按时间顺序返回所有极大可放行区间组成的元组。区间 (start, stop)
含起点、不含终点，不能有空区间，连续区间要合并。没有机会返回
空元组。新流量会使预测失效，实际执行前须重新判断。

使用精确整数比较。时间 O(两组事件总数)，除输出外额外空间 O(1)。
禁止逐毫秒扫描。提示　类比 Go 合并两个有序事件流，先想清楚
同一时刻过期的两组事件应何时一起生效。复盘　为何不能在时间轴
上二分查找第一次放行？
"""

HOOK = "forecast_peak_retries"
Times = tuple[int, ...]


def solve(
    originals: Times, retries: Times, now: int, window: int, numerator: int, denominator: int,
) -> tuple[tuple[int, int], ...]:
    raise NotImplementedError("TODO LAB-568")


def check():
    assert solve((), (), 0, 10, 1, 1) == ()
    assert solve((), (2,), 10, 10, 1, 1) == ()
    assert solve((0,), (), 9, 10, 1, 1) == ((9, 10),)
    assert solve((2,), (2,), 4, 10, 1, 1) == ()
    assert solve((5, 9), (3, 7), 11, 10, 1, 1) == ((13, 15), (17, 19))
    assert solve((2, 5, 8), (2, 6), 8, 10, 1, 1) == ((8, 15), (16, 18))
    assert solve((5, 5, 9, 9), (3, 3), 10, 10, 1, 2) == ((13, 19),)
    assert solve((5, 8), (1, 2, 3), 10, 10, 1, 2) == ((13, 15),)
    assert solve((8,), (3,), 10, 10, 2, 1) == ((10, 18),)
    n = 10**30
    assert solve((0,), (), 0, n, n - 1, n) == ()
    assert solve((9,), (1,), n, n, 1, 1) == ((n + 1, n + 9),)
    assert solve((0,), (), 0, n, 1, 1) == ((0, n),)
