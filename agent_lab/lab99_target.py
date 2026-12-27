"""LAB-99 · 选出预算内仍能完成的最高优先级结论。

findings 是 LAB-98 的合法判定，已从高到低排列。prices 只含允许继续调用的
工具和正整数点数。budget 为非负剩余额度。blocked 永远不可选。supported
无需再花费。pending 的所有缺项必须都在价格表中且总价不超过剩余额度。
返回第一个可行项的零基下标，无可行项返回 None。缺项名称互异，
不同规则互为替代方案，不累加各方案的开销。不得修改输入。
提示　像 Go 调度器做准入检查一样，先弄清预算约束针对单次调用还是整条路径。
复盘　高优先级结论仍能补查时，为什么不能一遇到较低级别的已支持结论就停止？
"""

from .casework import Finding

HOOK = "target"


def solve(findings: tuple[Finding, ...], prices: dict[str, int], budget: int) -> int | None:
    raise NotImplementedError("TODO LAB-99")


def check():
    blocked = Finding("blocked", (), ())
    ready = Finding("supported", (), (1,))
    pair = Finding("pending", ("x", "y"), ())
    one = Finding("pending", ("y",), ())
    prices = {"x": 2, "y": 3}
    rows = (blocked, pair, one, ready)
    result = solve(rows, prices, 5)
    assert type(result) is int and result == 1, "刚好覆盖全部缺项"
    assert solve(rows, prices, 4) == 2, "只够第一步不代表整条路径可行"
    assert solve(rows, {"y": 3}, 100) == 2, "缺权限"
    assert solve(rows, {}, 0) == 3, "已有证据不再扣费"
    assert solve((one, ready), prices, 3) == 0
    assert solve((blocked, pair), prices, 4) is None
    assert solve((), prices, 5) is None
    assert prices == {"x": 2, "y": 3}
