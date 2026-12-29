"""离线诊断工单。补查预算与模型修订次数各自独立。"""

from dataclasses import dataclass, replace

from .latency_metrics import (Bucket, LatencyClaim, LatencySample, PercentileRange,
                              ProbeOutcome, ProbePlan, ShardHistogram, ShardWindow,
                              TargetBounds, ThresholdCount)


@dataclass(frozen=True)
class ReviewResult:
    status: str
    approved: LatencyClaim | None
    revisions: int
    issues: tuple[str, ...]


def diagnose(policy):
    samples = (
        LatencySample("a", 90, (Bucket(300, "ms", 90), Bucket(None, "us", 90))),
        LatencySample("b", 10, (Bucket(100, "ms", 0), Bucket(500, "ms", 10), Bucket(None, "us", 10))),
    )
    rows = tuple(ShardWindow(s.source, s.total, policy.normalize_latency(s)) for s in samples)
    before = policy.bound_latency_target(rows, 9500, 300_000)
    if before != TargetBounds("unknown", 95, 90, 100, ("b",)):
        raise ValueError("补查前乙的十次查询均跨越阈值")
    costs = {"a": 1, "b": 3}
    plan = policy.plan_latency_probes(rows, before, 300_000, costs, 3)
    if plan != ProbePlan(("b",), 3, 10):
        raise ValueError("仅乙需要补查")
    calls = []

    def probe(source, limit):
        calls.append((source, limit))
        if calls != [("b", 300_000)]:
            raise ValueError("本工单只允许补查乙一次")
        return ThresholdCount("b", 300_000, 5)

    outcome = policy.execute_latency_plan(rows, plan, 300_000, costs, 3, probe, policy.refine_latency_window)
    if not calls or outcome.spent != 3 or outcome.timeouts or outcome.rejected:
        raise ValueError("补查应成功且花费三点")
    after = policy.bound_latency_target(outcome.windows, 9500, 300_000)
    histograms = tuple(ShardHistogram(w.source, w.bands) for w in outcome.windows)
    merged = policy.merge_latency_shards(("a", "b"), histograms)
    interval = policy.locate_percentile(merged, 9500)
    if after != TargetBounds("met", 95, 95, 95) or interval != PercentileRange(95, None, 300_000):
        raise ValueError("分片计数和合并直方图应同时支持 P95 达标")
    if policy.check_latency_target("fleet", merged, interval, 300_000, probe) != "met":
        raise ValueError("无需再次查询就能判断达标")
    return outcome, after


def report_scene(policy, case):
    if case == "metrics-report-demo":
        return ("全库 100 次查询，补查花 3 点，恰好 95 次不超过 300 ms。",
                "初稿漏记费用，第二稿修好了费用却写错总量，第三稿又回到初稿。",
                "继续修订还值得吗？停止时可以把哪一稿交给用户？")
    if policy.revise_latency_claim is None:
        raise ValueError("需要 LAB-380")
    good = LatencyClaim(9500, 300_000, 100, "met", 95, 95, 3, (("a", "exact"), ("b", "exact")))
    first = replace(good, spent=0)
    second = replace(good, total=99)
    feedback = []
    flow = case == "metrics-report-flow"
    if flow:
        outcome, bounds = diagnose(policy)

    def audit(draft):
        if flow:
            return policy.audit_latency_claim(outcome, bounds, 9500, 300_000, draft)
        return ("spent",) if draft == first else ("total",)

    def revise(draft, issues):
        feedback.append((draft, issues))
        if len(feedback) > 2:
            raise ValueError("草稿循环后不应再调用模型")
        if flow:
            return good
        return second if draft == first else first

    result = policy.revise_latency_claim(first, 3, audit, revise)
    if flow:
        if feedback != [(first, ("spent",))] or result != ReviewResult("approved", good, 1, ()):
            raise ValueError("仅可交出重新审查通过的修订稿")
        return ("补查乙一次，花费 3 点。初稿漏记费用，修订一次后通过。",
                "100 次中有 95 次不超过 300 ms，P95 达标。")
    if feedback != [(first, ("spent",)), (second, ("total",))] or result != ReviewResult(
            "cycle", None, 2, ("spent",)):
        raise ValueError("回到初稿时应立即停止，保留初稿的问题代码")
    return ("两次修订后回到初稿。停止调用模型，扣留所有未通过的草稿。",)
