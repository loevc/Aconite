"""订单工单的离线复核。单练按步骤注入已核验的上游数据。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Step:
    number: int
    scene: str
    hook: str
    question: str
    inputs: tuple
    expected: object


STEPS = (
    Step(394, "joint-candidates", "merge_candidates",
         "同一次调用有三个候选，偏移 0 ms 可能吗？",
         (((2, 4), (-4, -2), (-2, -1)),),
         ((-4, -1), (2, 4))),
    Step(395, "joint-domains", "intersect_domains",
         "第二次调用只允许 -3 到 3 ms，第一次留下的空洞能填上吗？",
         (((-4, -1), (2, 4)), ((-3, 3),)),
         ((-3, -1), (2, 3))),
    Step(396, "joint-congestion", "find_congestion",
         "两个请求恰好在 2 ms 交接，拥堵会中断吗？",
         (((0, 8), (2, 4), (0, 2), (6, 8)), 2),
         ((0, 4), (6, 8))),
    Step(397, "joint-overlap-bounds", "bound_congestion",
         "只检查允许偏移的端点，会漏掉最长重叠吗？",
         (((-3, -1), (2, 3)), ((0, 4), (6, 8)), (2, 6)),
         (2, 2, 4, -2)),
    Step(398, "joint-coverage", "classify_coverage",
         "执行 4 ms，要求至少 75% 落在拥堵期，能否断言达标？",
         ((2, 2, 4, -2), 4, 7500),
         "mixed"),
    Step(399, "joint-contrast", "verify_contrast",
         "模型给出的正反样本都能在原始窗口上复现吗？",
         (((-3, -1), (2, 3)), ((0, 4), (6, 8)), (2, 6), 7500, ((2, 2), (-2, 4))),
         True),
    Step(400, "joint-probe-cut", "choose_probe_cut",
         "一次二值探测最多能把五个偏移缩小到几个？",
         (((-3, -1), (2, 3)), (("fast", -3, 1), ("mid", -1, 2), ("far", 3, 1)), 2),
         ("mid", -1, 2)),
    Step(401, "joint-probe-receipts", "apply_probe_receipts",
         "版本 6 与版本 7 的回答相反，哪些偏移还可信？",
         (((-3, -1), (2, 3)), ("mid", -1, 2), 7, ((6, "mid", False), (7, "mid", True))),
         ((-3, -1),)),
    Step(402, "joint-refinement", "audit_refinement",
         "收窄偏移后，最短重叠增加但见证偏移变小，合理吗？",
         ((2, 2, 4, -2), (3, -3, 4, -2), "mixed", "always"),
         "ok"),
    Step(403, "joint-claim", "compile_joint_claim",
         "探测后覆盖达标，哪些证据必须跟随结论？",
         ("always", ("pool", "db", "mid", "q1", "q2"),
          ("meets", ("q1", "q2", "db", "pool", "mid"))),
         ("meets", ("db", "mid", "pool", "q1", "q2"))),
    Step(404, "joint-release", "gate_release",
         "工单已更新且数据库引用权限撤销，应优先处理什么？",
         (7, 8, "ok", ("meets", ("db", "mid", "pool", "q1", "q2")),
          frozenset(("pool", "mid", "q1", "q2"))),
         "deny"),
)
CASES = {step.scene: (step.number,) for step in STEPS}
CASES.update({step.scene + "-demo": () for step in STEPS})
CASES["joint-review-demo"] = ()
CASES["joint-review-flow"] = tuple(step.number for step in STEPS)


def evaluate(policy, step, inputs):
    solve = getattr(policy, step.hook)
    if solve is None:
        raise ValueError(f"需要 LAB-{step.number}")
    result = solve(*inputs)
    if result != step.expected:
        raise ValueError(f"LAB-{step.number} 请复核 {step.question} 当前结果 {result!r}")
    return result


def review(policy):
    """回放固定工单。每一步都检查上游结果，再交给下一步。"""
    candidates, intersect, congestion, bounds, classify, contrast, choose, apply, audit, compile_claim, gate = STEPS
    first = evaluate(policy, candidates, candidates.inputs)
    domain = evaluate(policy, intersect, (first, intersect.inputs[1]))
    busy = evaluate(policy, congestion, congestion.inputs)
    query = bounds.inputs[2]
    duration, bp = query[1] - query[0], classify.inputs[2]
    before = evaluate(policy, bounds, (domain, busy, query))
    old = evaluate(policy, classify, (before, duration, bp))
    samples = ((before[1], before[0]), (before[3], before[2]))
    evaluate(policy, contrast, (domain, busy, query, bp, samples))
    probe = evaluate(policy, choose, (domain, *choose.inputs[1:]))
    revision, receipts = apply.inputs[2:]
    narrowed = evaluate(policy, apply, (domain, probe, revision, receipts))
    after = policy.bound_congestion(narrowed, busy, query)
    if after != audit.inputs[1]:
        raise ValueError("LAB-397 请用探测后的偏移重新计算")
    new = policy.classify_coverage(after, duration, bp)
    if new != audit.inputs[3]:
        raise ValueError("LAB-398 请检查恰好达到阈值的情况")
    checked = evaluate(policy, audit, (before, after, old, new))
    claim = evaluate(policy, compile_claim, (new, *compile_claim.inputs[1:]))
    visible = frozenset(compile_claim.inputs[1])
    for current, expected in ((revision, "release"), (revision + 1, "refresh")):
        if policy.gate_release is None or policy.gate_release(revision, current, checked, claim, visible) != expected:
            raise ValueError("LAB-404 请区分当前快照和过期快照")
    evaluate(policy, gate, (revision, revision + 1, checked, claim, visible - {"db"}))
    return (f"探测前 {old}，探测后 {new}。重叠 {after[0]} 至 {after[2]} ms，不能推断因果。",
            "模拟三种发布条件：原快照可放行，版本变化须重算，权限撤销则拒绝。未发送报告。")


def play(policy, case):
    if case == "joint-review-demo":
        return ("订单查询执行 4 ms，目标是至少 3 ms 落在连接池拥堵期。",
                "两个时钟间有五个可行偏移，只能再做一次只读探测。",
                "即使证据达标，工单更新或权限撤销时还可以发布吗？")
    if case == "joint-review-flow":
        return review(policy)
    step = next(s for s in STEPS if s.scene == case.removesuffix("-demo"))
    if case.endswith("-demo"):
        return (step.question, f"输入 {step.inputs!r}")
    result = evaluate(policy, step, step.inputs)
    return (step.question, f"复核通过 {result!r}")
