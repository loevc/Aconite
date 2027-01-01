"""LAB-626 收官题　数据库连不上，请查原因，禁止重启。

候选解释是“连接池耗尽”。运行时只接受有依据的只读报告。states
是已去重的 (结论编号, 复核状态) 流。freshness 是整份报告的时效
结果 (状态, 连续起点)。evidence 按报告顺序给出 (结论编号, 来源,
方向)，方向为 support 或 oppose，来自本地标注。一个结论可以重复
引用同一条记录，重复时来源和方向一致。visible 是可披露编号集合。
输入格式合法，证据可能引用未知编号。无需完成前题。

返回 (裁决, 引用编号元组)。依次遵守以下只读工单规则。
1. 时效状态不是 current 时返回 ("hold", ())，不要消费另外两条流。
2. 仅使用复核为 passed 的结论。任一通过的证据不可披露时返回
   ("restricted", ())，避免隐藏反证后仍下结论。未知编号不算通过。
3. 有通过的反证时返回 ("review", 全部通过的反证编号)，按首次
   出现顺序去重，不受支持票数影响。
4. 其余情况按来源去重，每个来源取第一条通过的支持证据，按证据
   顺序列出。至少两个来源返回 ("supported", 前两个编号)，否则
   返回 ("insufficient", 已有编号元组)。这是本题的报告门槛。

只返回结构化裁决。supported 仅表示候选解释有支持，不能断言
唯一根因。任何裁决都不授权重启或调用工具。两条流各读至多一次，
总输入长度 N，目标期望时间和空间 O(N+1)。提示　类比 Java 后端
的响应过滤器，区分内部审查与对外披露。复盘　已有两个独立来源
支持时，为什么仍要检查流末尾的记录？
"""

from collections.abc import Iterable

HOOK = "decide_diagnosis"
State = tuple[int, str]
Evidence = tuple[int, str, str]


def solve(
    freshness: tuple[str, int | None], states: Iterable[State],
    evidence: Iterable[Evidence], visible: frozenset[int],
) -> tuple[str, tuple[int, ...]]:
    raise NotImplementedError("TODO LAB-626")


def check():
    def forbidden():
        raise AssertionError("时效未通过时不得读取结论或证据")
        yield

    for status in (("warming", 0), ("stale", None), ("unmatched", None)):
        assert solve(status, forbidden(), forbidden(), frozenset()) == ("hold", ())

    states = ((1, "failed"), (2, "ready"), (3, "skipped"), (4, "passed"),
              (5, "passed"), (6, "passed"), (7, "passed"), (8, "passed"))
    public = frozenset(range(4, 9))
    facts = ((6, "log", "support"), (4, "log", "support"),
             (5, "metrics", "support"), (7, "probe", "support"))
    against = (8, "trace", "oppose")

    def run(rows, allowed=public):
        return solve(("current", 0), iter(states), iter(rows), allowed)

    assert run(()) == ("insufficient", ())
    assert run(tuple((i, "trace", "oppose") for i in (1, 2, 3, 99)) + facts[:2]) == (
        "insufficient", (6,))
    assert run(facts) == ("supported", (6, 5))
    assert run(facts + (against, against)) == ("review", (8,))
    assert run((against, (4, "trace", "oppose"), against)) == ("review", (8, 4))
    assert run(facts + (against,), public - {8}) == ("restricted", ())
    assert run((against,) + facts, public - {7}) == ("restricted", ())
