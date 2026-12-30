"""LAB-454 生成器读完证据就一定披露了所有异常吗？

evidence 是 LAB-448 的 (版本, 状态) 单次迭代器，按版本严格递增。
verified 无需披露，其他状态都必须在报告的异常清单中原样出现一次。
findings 是报告已解析的同形迭代器，按版本非递减排列，可重复、可跳号。
输入类型与顺序可信。只核对结构化清单，不推断自然语言的含义。

按版本升序返回差异元组，每个版本最多一项 (版本, 原因)，无差异返回 ()。
按以下优先级判定。
1. 同一版本在清单中出现多次为 duplicate，即使各次状态不同或证据不存在。
2. 清单列出了不存在或已 verified 的版本为 extra。
3. 需要披露但未列出为 missing。列出一次但状态不一致为 changed。
4. 其余不输出。错报一条、漏报另一条可能让 Agent 把排查方向引向错误副本。

只顺序读取两路各一次，不按版本逐号扫描。除输出外只保留常数行，
不能将整路输入或同版本重复项全部装入内存。
提示　类比数据库的归并连接。比较两路当前版本，考虑一侧耗尽时另一侧
还有哪些记录。复盘　如果模型输出的清单乱序、字段缺失或版本是布尔值，
应在哪一层拦截，才能维持本题的输入约定？
"""

from collections.abc import Iterator

HOOK = "compare_audit_findings"
Row = tuple[int, str]


def solve(evidence: Iterator[Row], findings: Iterator[Row]) -> tuple[Row, ...]:
    raise NotImplementedError("TODO LAB-454")


def check():
    n = 10**15
    rows = ((2, "verified"), (5, "legacy"), (8, "pending"), (n, "drift"))
    assert solve(iter(()), iter(())) == ()
    assert solve(iter(rows), iter(rows[1:])) == ()
    assert solve(iter(rows), iter(())) == ((5, "missing"), (8, "missing"), (n, "missing"))
    assert solve(iter(()), iter(rows[:2])) == ((2, "extra"), (5, "extra"))
    report = ((1, "pending"), (2, "verified"), (5, "drift"), (6, "legacy"),
              (6, "legacy"), (n, "drift"), (n, "pending"), (n + 1, "legacy"))
    assert solve(iter(rows), iter(report)) == (
        (1, "extra"), (2, "extra"), (5, "changed"), (6, "duplicate"),
        (8, "missing"), (n, "duplicate"), (n + 1, "extra"))
    assert solve(iter(rows[1:3]), iter((rows[1], (8, "verified")))) == ((8, "changed"),)
    assert solve(iter(rows[:1]), (rows[0] for _ in range(10000))) == ((2, "duplicate"),)
    assert solve(iter(rows[1:3]), iter((rows[1], rows[1], rows[2]))) == ((5, "duplicate"),)
