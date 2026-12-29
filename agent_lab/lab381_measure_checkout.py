"""LAB-381 请求耗时一秒，能否归因于慢 SQL？

trace 记录一次已结束的连接申请。requested 为申请时刻，acquired 为取得连接
的时刻，finished 为归还时刻。若 acquired 为 None，表示等待至 finished 时
超时，从未拿到连接，不能有查询记录。所有时刻为同一单调时钟上的非负整数
毫秒，排除 bool，必须满足申请不晚于取得、取得不晚于归还，或申请不晚于超时。

本题只处理单条串行连接，查询记录完整，可乱序或重传。call_id 为可信的
非空调用编号。每段 [start, end) 必须有正长度并完整落在持有期间。
相同编号、相同起止的记录只计一次。相同编号内容不同，或不同编号的
区间有重叠，都要拒绝。相邻区间合法。每条原始记录都要校验，违规抛 ValueError。

返回 PoolTiming，依次记录等待时间、持有时间、查询调用总时间、持有期间
未被查询调用覆盖的时间。后两者之和等于持有时间。超时仅计等待。
不修改输入，不能逐毫秒展开。查询调用是客户端测量，可能包含网络等待。

提示：类比 Go 的 db.Conn、conn.QueryContext 和 conn.Close，分别画出计时区间。
复盘：如果只知道持有连接但未调用查询，能否断定发生了连接泄漏？
"""

from dataclasses import replace
from itertools import permutations

from .pool_trace import Checkout, PoolTiming, QueryCall

HOOK = "measure_checkout"


def solve(trace: Checkout) -> PoolTiming:
    raise NotImplementedError("TODO LAB-381")


def check():
    a = QueryCall("a", 10, 13)
    b = QueryCall("b", 13, 17)
    c = QueryCall("c", 19, 20)
    base = Checkout("r", 3, 10, 20)
    for order in permutations((a, b, c, a)):
        assert solve(replace(base, calls=order)) == PoolTiming(7, 10, 8, 2)
    assert solve(base) == PoolTiming(7, 10, 0, 10)
    assert solve(replace(base, acquired=None)) == PoolTiming(17, 0, 0, 0)
    assert solve(Checkout("x", 0, 0, 0)) == PoolTiming(0, 0, 0, 0)
    assert solve(Checkout("x", 9, None, 9)) == PoolTiming(0, 0, 0, 0)
    assert solve(Checkout("x", 1, 1, 10**15, (a,))) == PoolTiming(0, 10**15 - 1, 3, 10**15 - 4)
    invalid = [replace(base, acquired=None, calls=(a,)), replace(base, requested=11),
               replace(base, acquired=21), replace(base, acquired=None, finished=2)]
    for bad in (-1, True, 10.0):
        for field in ("requested", "acquired", "finished"):
            invalid.append(replace(base, **{field: bad}))
    for broken in (replace(a, start=10.0), replace(a, end=13.0), replace(a, end=12),
                   replace(a, call_id="other"), QueryCall("d", 9, 10), QueryCall("d", 20, 21),
                   QueryCall("d", 13, 13), QueryCall("d", 17, 15), QueryCall("d", 12, 14)):
        invalid.append(replace(base, calls=(a, broken)))
    for trace in invalid:
        try:
            solve(trace)
        except ValueError:
            continue
        raise AssertionError(f"应拒绝不一致的连接轨迹 {trace!r}")
