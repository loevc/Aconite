"""LAB-102 · 将相对时间请求收窄到工单可读的日志范围。

query 已由 LAB-101 校验。now 是调用开始时的分钟数。用户请求最近 minutes 个
完整分钟，即 [now - minutes, now)。grant 指定唯一服务、允许读取的半开时间区间
和单页最大行数。授权描述数据范围，end 并非调用权限过期时间。
服务精确匹配且两个区间有交集时，返回交集的 Scope，行数取两者允许的较小值。
其他情况返回 None。输入均合法。不要把相邻但不重叠的区间当成授权。
提示　类比 Java 后端按工单时间过滤审计记录。先固定一次时钟，翻页时沿用它。
复盘　若查询被收窄后没有返回日志，能否断言请求的整个时间段没有异常？
"""

from .logtool import Query, Scope

HOOK = "scope"


def solve(query: Query, grant: Scope, now: int) -> Scope | None:
    raise NotImplementedError("TODO LAB-102")


def check():
    q = Query("db", 6, 5)
    grant = Scope("db", 4, 12, 3)
    assert solve(q, grant, 7) == Scope("db", 4, 7, 3)
    assert solve(q, grant, 15) == Scope("db", 9, 12, 3)
    assert solve(Query("db", 2, 1), grant, 10) == Scope("db", 8, 10, 1)
    assert solve(Query("db", 20, 8), grant, 16) == grant
    assert solve(q, grant, 4) is None
    assert solve(q, grant, 18) is None
    assert solve(Query("api", 6, 5), grant, 10) is None
