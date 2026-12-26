"""LAB-39 · 把乱序返回的工具结果还给正确的调用。

按 calls 的原始声明顺序返回 Result 元组。每个 Call.key 和 Result.key 必须非空且
不全为空白，分别在各自输入中唯一。两侧的 key 必须一一对应，同一 key 的工具名
也必须完全相同。任何违反均抛 ValueError，不能只交付成功匹配的子集。
同一个工具可以被调用多次。标识按原值比较，不裁剪。空批次合法。
提示　类比 RPC 请求与异步响应。用工具名或到达顺序关联会丢失哪些信息？
复盘　如果另一工单复用了相同的调用 ID，运行时还应该隔离哪些边界？
"""

from .dialogue import Call, Result

HOOK = "correlate"


def solve(calls: tuple[Call, ...], results: tuple[Result, ...]) -> tuple[Result, ...]:
    raise NotImplementedError("TODO LAB-39")


def check():
    a, b = Call("z", "logs"), Call("a", "logs")
    x, y = Result("z", "logs", "first"), Result("a", "logs", "second")
    assert solve((), ()) == (), "空批次"
    assert solve((a, b), (y, x)) == (x, y), "同名工具，按调用顺序"
    assert solve((b, a), (x, y)) == (y, x), "不要按字典序排列"
    for calls, replies in (
        ((a,), ()), ((), (x,)), ((a,), (x, y)), ((a, b), (x, x)), ((a, a), (x, x)),
        ((a,), (Result("z", "disk", "first"),)), ((a,), (Result("z ", "logs", ""),)),
        ((a, b), (x, Result("u", "logs", ""))),
        ((Call(" ", "logs"),), (Result(" ", "logs", ""),)),
    ):
        try:
            solve(calls, replies)
        except ValueError:
            continue
        raise AssertionError((calls, replies))
