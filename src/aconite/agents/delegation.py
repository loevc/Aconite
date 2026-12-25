"""第 22 周 · 多角色任务委派。"""

# ACN-148 · 委派契约
# 每份委派显式携带任务、接收者、允许访问的证据和执行额度。使用独立编号防止相同任务下不同角色的结果串线。
from dataclasses import dataclass
from uuid import uuid4

from ..security import Material, Level
from ..tools.access import Access, Grant


@dataclass(frozen=True)
class Assignment:
    id: str
    role: str
    objective: str
    actor: Access
    refs: frozenset[str]
    quota: int


# ACN-149 · 最小委派
# 子任务只能使用父任务有效权限的子集。执行身份沿用原用户，委派编号进入任务标识，使原任务审批不能直接复用。
def delegate(parent: Access, role: str, objective: str, grants: frozenset[Grant],
             refs: frozenset[str], quota: int) -> Assignment:
    if quota <= 0 or not role.strip() or not objective.strip():
        raise ValueError("委派信息不完整")
    if not grants <= parent.grants & parent.scope:
        raise PermissionError("禁止扩权")
    key = uuid4().hex
    actor = Access(parent.user, f"{parent.task}/{key}", grants, grants)
    return Assignment(key, role, objective, actor, refs, quota)


# ACN-150 · 预算划分
# 整数除法留下的余额依次分给前几个角色。父任务应先留出汇总额度，未使用份额不能同时返还和继续消费。
def allocate(total: int, roles: list[str], reserve: int) -> dict[str, int]:
    if not roles or len(set(roles)) != len(roles) or not 0 <= reserve <= total - len(roles):
        raise ValueError("角色或额度无效")
    base, extra = divmod(total - reserve, len(roles))
    return {role: base + int(i < extra) for i, role in enumerate(roles)}


# ACN-151 · 角色上下文
# 先核对每条证据的实际身份与敏感度，再交给角色。传入材料应已由外层过滤，不把其他角色的对话附在任务里。
def packet(job: Assignment, rows: dict[str, Material], ceiling: Level) -> tuple[Material, ...]:
    result = []
    for ref in sorted(job.refs):
        row = rows.get(ref)
        if not row or row.ref != ref or row.owner != job.actor.user or row.level > ceiling:
            raise PermissionError("证据不可交付")
        result.append(row)
    return tuple(result)


# ACN-152 · 结果接收
# 发送者身份来自可信调度器。引用必须属于委派集合，已消耗额度由执行器提供，不能由模型自行声明。
@dataclass(frozen=True)
class Report:
    job_id: str
    conclusion: str
    refs: frozenset[str]


def receive(job: Assignment, sender: str, report: Report, consumed: int) -> Report:
    if sender != job.role or report.job_id != job.id or not report.refs <= job.refs:
        raise PermissionError("交接范围不符")
    if not 0 <= consumed <= job.quota or not report.conclusion.strip():
        raise ValueError("结果或计量无效")
    return report


# ACN-153 · 分歧处理
# 只聚合回答同一个问题的报告。缺少证据、重复回执或意见分歧时交给人工复核，即使多数一致也不自动执行动作。
def consensus(reports: list[Report]) -> str | None:
    if not reports or any(not r.refs for r in reports):
        return None
    if len({r.job_id for r in reports}) != len(reports):
        raise ValueError("重复报告")
    answers = {r.conclusion for r in reports}
    return answers.pop() if len(answers) == 1 else None


# ACN-154 · 协作编排
# 调度器提供受限输入和计量，角色只返回观点与引用。缺失角色不能当作同意，真实并发需独立控制超时与取消。
def coordinate(jobs: list[Assignment], rows: dict, workers: dict, ceilings: dict, total: int):
    if not jobs or sum(j.quota for j in jobs) > total:
        raise ValueError("预算不足")
    if len({(j.actor.user, j.objective) for j in jobs}) != 1:
        raise ValueError("仅可合并同一用户同一目标")
    if len({j.role for j in jobs}) != len(jobs):
        raise ValueError("角色重复")
    reports = []
    for job in jobs:
        bundle = packet(job, rows, ceilings[job.role])
        reply, cost = workers[job.role](job.id, job.objective, bundle)
        reports.append(receive(job, job.role, reply, cost))
    return consensus(reports), tuple(reports)
