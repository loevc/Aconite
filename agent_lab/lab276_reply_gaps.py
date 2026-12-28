"""LAB-276 消息源尚未给出回复总数时，能否判断所有回复已到齐？

运行时已按问题与报告版本过滤。seen 是收到的序号，可能乱序、重复。count 为
None 时表示没有结束标记，返回 None。封存后 count 是非负整数，合法序号为 1..count。
返回缺失序号组成的最大连续闭区间，按起点升序排列。空批或没有缺失时返回空元组。
同号的内容是否一致由 275 检查，此处只关心序号覆盖。

count 非法、序号非正或超过已知总数，均抛 ValueError。只接受整数，排除 bool。
即使尚未封存也要检查已知的输入错误。总数可达十亿，时间和空间开销应仅取决于
收到的记录数和输出区间数，不能遍历所有可能序号。

提示：像 Go 消费者请求补拉日志一样，比较相邻位置，别忘记首尾两段。
复盘：为什么“已收到的序号连续”和“本批已完整”需要不同的证据？
"""

HOOK = "reply_gaps"


def solve(count: int | None, seen: tuple[int, ...]) -> tuple[tuple[int, int], ...] | None:
    raise NotImplementedError("TODO LAB-276")


def check():
    assert solve(None, (2, 1)) is None
    assert solve(None, ()) is None
    assert solve(0, ()) == ()
    assert solve(4, ()) == ((1, 4),)
    assert solve(3, (3, 1, 2, 1)) == ()
    assert solve(9, (7, 3, 4, 7)) == ((1, 2), (5, 6), (8, 9))
    assert solve(5, (1, 3, 5)) == ((2, 2), (4, 4))
    assert solve(100_000, (2, 99_999)) == ((1, 1), (3, 99_998), (100_000, 100_000))
    for count, seen in ((-1, ()), (True, ()), (2.0, ()), (0, (1,)), (2, (3,)),
                        (None, (0,)), (None, (True,)), (None, (1.5,)), (3, (-1,))):
        try:
            solve(count, seen)
        except ValueError:
            continue
        raise AssertionError("必须拒绝无效的总数或序号")
