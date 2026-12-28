"""LAB-300 综合题：数据库连不上，现有证据支持“策略拦截”吗？

输入是已通过授权与整行核验的记录，类型和采集源由可信运行时标注。返回
(结论标签, 引用序号元组)。序号从 1 开始，指向原始 findings，不按过滤后的列表编号。
只考虑 trace 完全匹配的记录。kind 只可能是下列四种，origin 表示原始采集器。

按优先级选择第一种成立的情况：
1. 同时有 drop 和 pass，返回 conflict，引用最早的 drop、最早的 pass。即使
   两条来自同一采集器也算矛盾。有规则记录也不能跳过反证。
2. 有 drop 和 rule 且二者 origin 不同，返回 supported，按 (drop 序号, rule 序号)
   的字典序选最小合法对。允许 rule 在 drop 之前出现。此标签只表示支持该假设。
3. 有 timeout，返回 symptom，仅引用最早一次超时。
4. 其余情况返回 insufficient 和空元组。不要修改输入或输出自拟的诊断文字。

提示：类比 Go 后端按 trace ID 关联事件。先检查整批有无反证，再考虑哪两条记录独立。
进阶：能否只保留最早的两条来源不同的 rule，在线性时间内找到最佳配对？
复盘：为什么增加一份报告有时反而应降低结论的确定性？
"""

from .report_verdict import Finding

HOOK = "weigh_reports"


def solve(trace: str, findings: tuple[Finding, ...]) -> tuple[str, tuple[int, ...]]:
    raise NotImplementedError("TODO LAB-300")


def check():
    def f(kind, origin="gw", trace="q"):
        return Finding(trace, origin, kind)

    drop, passed, timeout = f("drop"), f("pass"), f("timeout")
    copy, rule = f("rule"), f("rule", "audit")
    other = f("drop", "audit")
    old = f("pass", trace="old")
    for findings in ((), (drop,), (passed,), (drop, copy), (old, rule), (drop, f("rule", "audit", "q2"))):
        assert solve("q", findings) == ("insufficient", ())
    assert solve("q", (old, timeout, timeout)) == ("symptom", (2,))
    assert solve("q", (copy, drop, timeout)) == ("symptom", (3,))
    assert solve("q", (copy, drop, other)) == ("supported", (3, 1))
    assert solve("q", (copy, drop, other, rule)) == ("supported", (2, 4))
    assert solve("q", (old, rule, drop, rule)) == ("supported", (3, 2))
    assert solve("q", (drop, rule, timeout, passed)) == ("conflict", (1, 4))
    assert solve("q", (old, passed, drop, passed, other)) == ("conflict", (3, 2))
    result = solve("old", (old, drop, f("drop", trace="old")))
    assert result == ("conflict", (3, 1)) and all(type(i) is int for i in result[1])
