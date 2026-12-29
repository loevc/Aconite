"""教学模型的输入前缀缓存。只比较离线 token ID，不加载模型或 KV 张量。"""

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class PrefixScope:
    tenant: str
    viewer: str
    grant_epoch: int
    model_revision: str
    tokenizer_revision: str
    adapter: str


@dataclass(frozen=True)
class PrefixEntry:
    name: str
    scope: PrefixScope
    tokens: tuple[int, ...]
    expires: int


@dataclass(frozen=True)
class PrefixHit:
    name: str | None
    reused: int


SCOPE = PrefixScope("北", "甲", 3, "model-7", "vocab-2", "diagnosis")
PROMPT = (11, 12, 13, 14, 21, 22, 23, 24, 31, 32, 33, 34)


@dataclass(frozen=True)
class PrefillBudget:
    window: int
    minimum: int
    requested: int
    points: int


@dataclass(frozen=True)
class PrefillPlan:
    decision: str
    fresh: int
    output: int
    reserved: int


def prefill_scene(policy, case):
    if case == "trace-prefill-demo":
        return ("上下文窗口 16，输入 12，其中 8 个 token 可复用。希望生成 6 个，至少需要 3 个。",
                "教学点数共 38。复用输入每个 1 点，新输入 3 点，输出 5 点。",
                "窗口和点数各允许生成多少？缓存刚好过期时还能开始吗？")
    if policy.budget_prefill is None:
        raise ValueError("需要 LAB-352")
    budget = PrefillBudget(16, 3, 6, 38)
    hit = PrefixHit("tools", 8)

    def check(prefix, limits, expected):
        plan = policy.budget_prefill(len(PROMPT), prefix, limits)
        if plan != expected:
            raise ValueError("分别核对完整输入占用、教学点数和最少输出要求")
        return (f"复用 {prefix.reused}，新算 {plan.fresh}，窗口 {limits.window}，"
                f"可用 {limits.points} 点 → {plan.decision}，输出上限 {plan.output}，预留 {plan.reserved} 点。")

    if case == "trace-prefill-window":
        full = PrefixHit("full", 12)
        return (check(full, budget, PrefillPlan("admit", 0, 4, 32)),
                check(full, replace(budget, window=14), PrefillPlan("context", 0, 0, 0)))
    if case == "trace-prefill-points":
        return (check(hit, budget, PrefillPlan("admit", 4, 3, 35)),
                check(hit, replace(budget, points=34), PrefillPlan("budget", 4, 0, 0)))
    if policy.select_prefix is None:
        raise ValueError("需要 LAB-351")
    entries = (PrefixEntry("tools", SCOPE, PROMPT[:9], 20),
               PrefixEntry("peer", replace(SCOPE, viewer="乙"), PROMPT, 30))
    lines = []
    for now, prefix, expected in ((19, hit, PrefillPlan("admit", 4, 3, 35)),
                                  (20, PrefixHit(None, 0), PrefillPlan("budget", 12, 0, 0))):
        selected = policy.select_prefix(SCOPE, PROMPT, entries, now, 4)
        if selected != prefix:
            raise ValueError("先检查缓存所属读者、到期时刻和完整块数")
        lines.append(f"第 {now} 秒，" + check(selected, budget, expected))
    return tuple(lines)


def prefix_scene(policy, case):
    if case == "trace-prefix-demo":
        return ("已缓存 12 个 token，每块 4 个。竖线表示块边界。",
                "旧输入  11 12 13 14 | 21 22 23 24 | 31 32 33 34",
                "新输入  11 12 13 14 | 21 99 23 24 | 31 32 33 34",
                "第 6 个 token 改变了。最后一块完全相同，能直接复用吗？")
    if policy.select_prefix is None:
        raise ValueError("需要 LAB-351")
    full = PrefixEntry("full", SCOPE, PROMPT, 20)
    short = replace(full, name="short", tokens=PROMPT[:9], expires=30)

    def check(tokens, entries, now, expected):
        hit = policy.select_prefix(SCOPE, tokens, entries, now, 4)
        if hit != expected:
            raise ValueError("核对授权范围、过期边界和从首位连续相同的完整块数")
        return f"第 {now} 秒，选中 {hit.name or '无'}，复用 {hit.reused}，需计算 {len(tokens) - hit.reused} 个 token。"

    if case == "trace-prefix-edit":
        early = (*PROMPT[:5], 99, *PROMPT[6:])
        late = (*PROMPT[:10], 99, PROMPT[11])
        return (check(early, (full,), 10, PrefixHit("full", 4)),
                check(late, (full,), 10, PrefixHit("full", 8)))
    if case == "trace-prefix-scope":
        peer = replace(full, name="peer", scope=replace(SCOPE, viewer="乙"))
        old = replace(full, name="old", scope=replace(SCOPE, grant_epoch=2))
        tuned = replace(full, name="tuned", scope=replace(SCOPE, adapter="summary"))
        return (check(PROMPT, (peer, old, tuned, short), 10, PrefixHit("short", 8)),
                check(PROMPT, (peer, old, tuned), 10, PrefixHit(None, 0)))
    return (check(PROMPT, (full, short), 19, PrefixHit("full", 12)),
            check(PROMPT, (full, short), 20, PrefixHit("short", 8)),
            check(PROMPT, (full, short), 30, PrefixHit(None, 0)))
