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
    Step(403, "joint-joint-claim", "compile_joint_claim",
         "探测后覆盖达标，哪些证据必须跟随结论？",
         ("always", ("pool", "db", "mid", "q1", "q2"),
          ("meets", ("q1", "q2", "db", "pool", "mid"))),
         ("meets", ("db", "mid", "pool", "q1", "q2"))),
)
CASES = {step.scene: (step.number,) for step in STEPS}
CASES.update({step.scene + "-demo": () for step in STEPS})


def evaluate(policy, step, inputs):
    solve = getattr(policy, step.hook)
    if solve is None:
        raise ValueError(f"需要 LAB-{step.number}")
    result = solve(*inputs)
    if result != step.expected:
        raise ValueError(f"LAB-{step.number} 请复核 {step.question} 当前结果 {result!r}")
    return result


def play(policy, case):
    step = next(s for s in STEPS if s.scene == case.removesuffix("-demo"))
    if case.endswith("-demo"):
        return (step.question, f"输入 {step.inputs!r}")
    result = evaluate(policy, step, step.inputs)
    return (step.question, f"复核通过 {result!r}")
