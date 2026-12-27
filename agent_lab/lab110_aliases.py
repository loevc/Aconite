"""LAB-110 · 不暴露原始账号，同时保留一张工单内的事件关联。

accounts 是当前工单的一批账号标识，非空字符串或 None。对每个非空标识，
输出它在本批第一次出现的零基位置，None 原样保留。精确匹配，不做大小写转换。
每次调用独立分配，不能缓存上次工单的映射。返回与输入等长的元组。
运行时把位置转换成局部标签，例如位置 2 显示为 U3。原始标识只在本地处理。
提示　类比 Go 请求作用域中的 map。缺少账号的行也占据一个位置。
复盘　两个工单中都出现 U1 时，能否断言是同一用户？频率和顺序仍透露什么？
"""

HOOK = "aliases"


def solve(accounts: tuple[str | None, ...]) -> tuple[int | None, ...]:
    raise NotImplementedError("TODO LAB-110")


def check():
    result = solve(("A", None, "A", "a", "B", "a"))
    assert result == (0, None, 0, 3, 4, 3), "位置不可压缩"
    assert all(i is None or type(i) is int for i in result)
    assert solve(("B", "A", "B")) == (0, 1, 0), "每次重新编号"
    assert solve((None, "A", None, "A")) == (None, 1, None, 1)
    assert solve(()) == ()
