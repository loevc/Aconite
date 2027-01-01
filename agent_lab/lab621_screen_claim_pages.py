"""LAB-621 复核行已获授权，读取它所在的整页也安全吗？

rows 是一次性 (来源, 页号, 有效窗口) 流，行号从 0 开始。窗口为
0 到 last 内的整数闭区间，None 表示从未成立。rows 包含各页全部
内容。页由 (来源, 页号) 唯一标识，只能整页读取。allowed 是允许
读取的行号集合。costs 是各来源的正整数费用，budget 是非负预算。

plan 为 (报价, 候选时点, 待复核行号元组)，字段类型正确。先核对
时点在 0 到 last 内，行号按报告顺序恰好列出当时不成立的所有行，
报价等于涉及的不同来源费用之和且不超预算。再要求每个涉及的页
上所有行均获授权，包括无需复核的其他行。任一条件不满足抛 ValueError。
不得漏读、拆页或改选时点。无需验证全局最优，也无需完成 LAB-620。

返回只读请求元组，每项为 (来源, 页号, 该页待复核行号元组)。
每页只出现一次，按首个待复核行出现的顺序排列，页内保持报告
顺序。授权范围只用于预检，请求中仅列待复核行。不要实际读取。

输入总长度 N，目标期望时间和空间 O(N+1)。提示　类比 Go 服务
按块读取归档。整页的权限信息可能在遇到首个请求行之前或之后
才出现。复盘　来源计费、页面授权和报告输出分别按什么粒度处理？
"""

from collections.abc import Iterable

HOOK = "screen_claim_pages"
Ids = tuple[int, ...]
Row = tuple[str, int, tuple[int, int] | None]
Request = tuple[str, int, Ids]


def solve(
    last: int, rows: Iterable[Row], plan: tuple[int, int, Ids],
    costs: dict[str, int], budget: int, allowed: frozenset[int],
) -> tuple[Request, ...]:
    raise NotImplementedError("TODO LAB-621")


def check():
    costs = {"log": 3, "probe": 5}
    rows = (("log", 1, (1, 2)), ("probe", 1, None), ("log", 2, (0, 0)),
            ("log", 1, None), ("log", 2, None), ("log", 1, (0, 1)), ("probe", 3, (1, 1)))
    ids = (1, 2, 3, 4)
    plan = (8, 1, ids)
    scope = frozenset(range(6))

    def run(proposal=plan, budget=8, allowed=scope):
        return solve(2, iter(rows), proposal, costs, budget, allowed)

    assert run() == (("probe", 1, (1,)), ("log", 2, (2, 4)), ("log", 1, (3,)))
    assert solve(0, iter((("log", 3, (0, 0)),)), (0, 0, ()), costs, 0, frozenset()) == ()
    for invalid in (
        (plan, 7, scope), (plan, 8, scope - {0}), (plan, 8, scope - {5}),
        (plan, 8, scope - {1}), ((7, 1, ids), 8, scope), ((11, 1, ids), 11, scope),
        ((8, 1, (1, 2, 3)), 8, scope), ((8, 1, (1, 2, 3, 4, 5)), 8, scope),
        ((8, 1, (2, 1, 3, 4)), 8, scope), ((8, 1, ids + (4,)), 8, scope),
        ((8, 3, tuple(range(7))), 8, frozenset(range(7))),
    ):
        try:
            run(*invalid)
        except ValueError:
            continue
        raise AssertionError("计划、预算和整页权限必须全部通过")
