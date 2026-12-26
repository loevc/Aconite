"""LAB-27 · 工具展示后，执行授权还有效吗？

request 是运行时绑定的调用。grants 是执行时读取的授权快照，每条授权独立。
存在一条同时匹配用户、工单、资源、工具且在有效期内、未撤销的授权时返回 True，
否则 False。有效期为左闭右开区间 [start, end)，now 是同一时钟的整数时刻。
字符串精确匹配，禁止拼接不同授权中的字段。上游已完成只读能力检查。
提示　像检查一条数据库记录那样逐行验证，考虑两条授权各满足一半条件的情况。
复盘　分布式环境里检查后到实际执行之间仍有时间差，执行端还需要什么保证？
"""

from dataclasses import replace

from .catalog import Grant, Request

HOOK = "permit"


def solve(request: Request, grants: tuple[Grant, ...], now: int) -> bool:
    raise NotImplementedError("TODO LAB-27")


def check():
    req = Request("lin", "t1", "db-a", "logs")
    ok = Grant(req, 3, 7)
    assert solve(req, (), 3) is False, "默认拒绝"
    for now in (3, 6):
        assert solve(req, (ok,), now) is True, "有效期内"
    for now in (2, 7, 8):
        assert solve(req, (ok,), now) is False, "有效期外"
    revoked = replace(ok, revoked=True)
    assert solve(req, (revoked,), 4) is False, "撤销"
    assert solve(req, (revoked, ok), 4) is True, "独立授权"
    mixed = tuple(replace(ok, request=replace(req, **{key: value})) for key, value in (
        ("user", "Lin"), ("ticket", "t2"), ("resource", "db-b"), ("tool", "status")))
    assert solve(req, mixed, 4) is False, "禁止跨授权拼接"
    assert solve(req, mixed + (ok,), 4) is True, "最后一条才满足所有条件"
