"""第 20 周 · 经验与策略改进。"""

# ACN-134 · 失败样本
# 从可观察轨迹提取任务类型、策略版本和结果。保留受控引用而非完整对话，避免二次传播私密数据。
from dataclasses import dataclass
from collections import defaultdict

from .skills import Skill
from .evaluation import Outcome, compare


@dataclass(frozen=True)
class Episode:
    trace: str
    family: str
    policy: str
    actions: tuple[str, ...]
    resolved: bool
    failure: str | None = None

    task_id: str = ""

    def __post_init__(self):
        if not self.trace or self.resolved == bool(self.failure):
            raise ValueError("成功与失败描述不一致")


# ACN-135 · 失败归因
# 只使用经过复核的归因标签。超时可能由服务、排队或重试引起，未知原因保留待查，不能自动归罪于提示词。
def breakdown(rows: list[Episode]) -> dict:
    buckets = defaultdict(set)
    for row in rows:
        if not row.resolved:
            buckets[(row.family, row.policy, row.failure)].add(row.trace)
    return {key: len(refs) for key, refs in buckets.items()}


# ACN-136 · 经验候选
# 按任务族、策略和动作序列归并。多次重复同一轨迹不增加置信度，失败反例与成功来源同时保存。
@dataclass(frozen=True)
class Pattern:
    family: str
    policy: str
    actions: tuple[str, ...]
    support: frozenset[str]
    exceptions: frozenset[str]


def patterns(rows: list[Episode]) -> list[Pattern]:
    groups = defaultdict(lambda: (set(), set()))
    for r in rows:
        groups[r.family, r.policy, r.actions][int(not r.resolved)].add(r.trace)
    return [Pattern(*key, frozenset(ok), frozenset(bad)) for key, (ok, bad) in groups.items()]


# ACN-137 · 提炼候选技能
# 只对已知工具名和无冲突的重复模式生成草案。历史动作不能直接当成可执行脚本，最低样本量也不能证明因果。
def draft(pattern: Pattern, names: frozenset[str], name: str, version: int) -> Skill:
    if len(pattern.support) < 2 or pattern.exceptions or not pattern.actions:
        raise ValueError("需要更多证据或人工分析反例")
    needs = frozenset(pattern.actions)
    if not needs <= names:
        raise PermissionError("含未知能力")
    return Skill(name, version, pattern.family, (pattern.family,), needs,
                 tuple(f"检查授权与参数后考虑使用 {tool}" for tool in pattern.actions))


# ACN-138 · 训练与评估隔离
# 同一任务的多次轨迹不能同时进入经验提炼与评估。按任务族内的原始任务标识排除重叠，不能只比较轨迹编号。
def holdout(records: list[Outcome], source_tasks: frozenset[str]) -> list[Outcome]:
    return [row for row in records if row.task not in source_tasks]


# ACN-139 · 改进门槛
# 复用第 8 周的批次比较。缺少成本证据、出现越权或质量没有改善时，候选仍留在草案区。
def eligible(before: list[Outcome], after: list[Outcome]) -> bool:
    result = compare(before, after)
    old, new = result["baseline"], result["candidate"]
    # compare 已保证两版试次数相等。只比较完整的整数总量，避免用已知部分代替整批。
    return (result["decision"] == "review" and result["quality_improved"]
            and old["total_tokens"] is not None and new["total_tokens"] is not None
            and new["total_tokens"] <= old["total_tokens"])


# ACN-140 · 人工接纳与回退
# 记录候选版本、上一版本、来源与审核者。审批只影响策略发布记录，实际技能登记仍走第 16 周的独立授权流程。
@dataclass(frozen=True)
class Promotion:
    skill: Skill
    previous: tuple[str, int] | None
    reviewer: str
    traces: frozenset[str]


def promote(skill: Skill, previous, reviewed: frozenset[Skill], reviewer: str,
            sources: list[Episode], before: list[Outcome], after: list[Outcome]) -> Promotion:
    excluded = frozenset(s.task_id for s in sources)
    if not excluded or "" in excluded:
        raise ValueError("缺少原始任务标识")
    before, after = holdout(before, excluded), holdout(after, excluded)
    if not before or not after or not reviewer.strip() or skill not in reviewed or not eligible(before, after):
        raise PermissionError("证据或审批不足")
    if any(r.version != f"{skill.name}@{skill.version}" for r in after):
        raise ValueError("评估记录与候选版本不符")
    if previous and (previous[0] != skill.name or previous[1] >= skill.version):
        raise ValueError("回退目标无效")
    return Promotion(skill, previous, reviewer, frozenset(s.trace for s in sources))
