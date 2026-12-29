"""LAB-379 模型的 P95 结论正确，整份报告就可以发布吗？

outcome 是 LAB-378 的可信执行结果。bounds 来自同一结果、同一百分位和阈值
的 LAB-375 裁决。draft 是模型提交的结构化草稿。只审查，禁止改写或补查。
一次返回全部问题代码的 tuple，每类最多一次，固定顺序如下。空元组表示通过。

target   百分位 basis_points 或阈值 limit_us 与提问不符。
total    查询总数与全部窗口的 total 之和不符，包括缺报。
verdict  结论与 bounds.verdict 不符，包括 unknown 和 no_data。
range    达标次数的任一端点与 bounds 不符，扩大或缩小都需修订。
spent    报告费用与 outcome.spent 不符。
evidence 逐分片证据标注有误。每个窗口必须恰好出现一次，顺序不限，
         禁止重复、遗漏或加入其他来源。每条为 (source, label) 字符串对。

证据标注按以下优先级取第一个匹配项。timeouts 中标 timeout，rejected 中标
rejected，bands 为 None 标 missing，bounds.uncertain 中标 partial，其余标
exact。exact 只表示该阈值的计数明确。草稿的数值字段必须是整数，排除 bool。
草稿外层类型和 evidence 的字符串对结构已经过解析器校验。

提示：类比 Java 服务对聚合 DTO 做跨字段校验。注意转成 Map 时重复键的行为。
复盘：为何超时与未调用都可能缺少直方图，但必须给用户不同的证据标注？
"""

from dataclasses import replace

from .latency_metrics import LatencyBand, LatencyClaim, ProbeOutcome, ShardWindow, TargetBounds

HOOK = "audit_latency_claim"


def solve(outcome: ProbeOutcome, bounds: TargetBounds, basis_points: int,
          limit_us: int, draft: LatencyClaim) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-379")


def check():
    rows = (ShardWindow("a", 1, (LatencyBand(1, 1), LatencyBand(None, 0))),
            ShardWindow("b", 2), ShardWindow("c", 1),
            ShardWindow("d", 2, (LatencyBand(None, 2),)), ShardWindow("e", 1))
    outcome = ProbeOutcome(rows, 2, ("b",), ("d",))
    bounds = TargetBounds("unknown", 7, 1, 7, ("b", "c", "d", "e"))
    labels = (("e", "missing"), ("b", "timeout"), ("c", "missing"),
              ("a", "exact"), ("d", "rejected"))
    valid = LatencyClaim(9500, 1, 7, "unknown", 1, 7, 2, labels)

    def audit(**changes):
        return solve(outcome, bounds, 9500, 1, replace(valid, **changes))

    assert audit() == ()
    assert audit(evidence=labels[::-1]) == ()
    assert audit(limit_us=True, total=5, verdict="met", minimum=2, maximum=2, spent=0,
                 evidence=()) == ("target", "total", "verdict", "range", "spent", "evidence")
    for field, bad, code in (("basis_points", 9500.0, "target"), ("total", 7.0, "total"),
                             ("spent", 2.0, "spent"), ("minimum", True, "range"),
                             ("maximum", 8, "range"), ("verdict", "breach", "verdict")):
        assert audit(**{field: bad}) == (code,)
    for bad in (labels[:-1], (*labels, labels[0]), (*labels, ("x", "exact")),
                (*labels[:-1], labels[0]), (*labels[:-1], ("d", "partial"))):
        assert audit(evidence=bad) == ("evidence",)
    partial = replace(outcome, rejected=())
    corrected = replace(valid, evidence=(*labels[:-1], ("d", "partial")))
    assert solve(partial, bounds, 9500, 1, corrected) == ()
    empty = LatencyClaim(9500, 1, 0, "no_data", 0, 0, 0, ())
    assert solve(ProbeOutcome((), 0), TargetBounds("no_data", None, 0, 0), 9500, 1, empty) == ()
