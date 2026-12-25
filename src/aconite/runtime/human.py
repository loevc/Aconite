"""第 11 周 · 人工介入。"""

# ACN-071 · 暂停与范围
# 保存待执行内容与已暂停版本。审批人看到的资源和参数必须与恢复时一致，不能让模型在恢复后替换目标。
from dataclasses import dataclass
from uuid import uuid4
import json

from .state import Task, Phase, transition, cancel
from .checkpoint import save, recover


@dataclass(frozen=True)
class Ticket:
    id: str
    key: str
    version: int
    reviewer: str
    payload: str
    expires: float


def pause(task: Task, reviewer: str, action: dict, expires: float) -> tuple[Task, Ticket]:
    waiting = transition(task, Phase.WAITING)
    raw = json.dumps(action, sort_keys=True, allow_nan=False)
    return waiting, Ticket(uuid4().hex, task.key, waiting.version, reviewer, raw, expires)


# ACN-072 · 人工决定
# 由已认证入口提供身份和选择，模型文本中的同意不算授权。受信应用保存决定，数据类本身无法证明身份。
@dataclass(frozen=True)
class Decision:
    ticket: Ticket
    approved: bool
    at: float


def decide(ticket: Ticket, user: str, approved: bool, now: float) -> Decision:
    if not user or user != ticket.reviewer or type(approved) is not bool:
        raise PermissionError("审批人或决定无效")
    if now >= ticket.expires:
        raise TimeoutError("申请过期")
    return Decision(ticket, approved, now)


# ACN-073 · 防止陈旧确认
# 只允许待审批的同一任务版本被恢复。另一端已经取消、拒绝或处理后，旧审批必须失效。
def require_waiting(task: Task, ticket: Ticket) -> None:
    if (task.key, task.version, task.phase) != (ticket.key, ticket.version, Phase.WAITING):
        raise RuntimeError("审批与当前任务不一致")


# ACN-074 · 恢复前复权
# 审批通过与当前有权执行是两个条件。恢复时再次读取实时授权，在最终执行入口仍需保留第三周的检查。
def resume(task: Task, decision: Decision, now: float, allowed) -> Task:
    ticket = decision.ticket
    require_waiting(task, ticket)
    if not decision.approved:
        return cancel(task)
    if not decision.at <= now < ticket.expires:
        raise TimeoutError("确认已失效")
    if not allowed(json.loads(ticket.payload)):
        raise PermissionError("当前权限已变化")
    return transition(task, Phase.RUNNING)


# ACN-075 · 持久化暂停
# 用户可能隔天回复。把待审批单放入单独的表，与暂停快照同一事务提交，避免只有状态没有审批材料。
def request(db, task: Task, reviewer: str, action: dict, expires: float) -> Ticket:
    waiting, ticket = pause(task, reviewer, action, expires)
    with db:
        db.execute("""CREATE TABLE IF NOT EXISTS tickets(
            id TEXT PRIMARY KEY, k TEXT, v INTEGER, reviewer TEXT, payload TEXT, expires REAL)""")
        db.execute("INSERT INTO tickets VALUES(?,?,?,?,?,?)",
                   (ticket.id, ticket.key, ticket.version, reviewer, ticket.payload, expires))
        # save 的连接上下文会提交事务，所以它必须是最后一次写入。
        save(db, waiting, "waiting")
    return ticket


# ACN-076 · 根据编号恢复
# 只从数据库恢复参数，外部回复只携带编号和选择。可追溯记录包含参数，实际部署需限制读取并控制保留期。
def fetch(db, ticket_id: str) -> Ticket:
    with db:
        row = db.execute("SELECT * FROM tickets WHERE id=?", (ticket_id,)).fetchone()
    if not row:
        raise LookupError("审批不存在")
    return Ticket(*row)


# ACN-077 · 一次性消费
# 保存新版本成功才交还动作。并发审批只能有一个版本写入成功，实际发送仍需按第 10 周流程先记录未决操作。
def resolve(db, ticket_id: str, user: str, approved: bool, now: float, allowed):
    ticket = fetch(db, ticket_id)
    task = recover(db, ticket.key)
    updated = resume(task, decide(ticket, user, approved, now), now, allowed)
    save(db, updated, ("approved:" if approved else "denied:") + ticket.id)
    return updated, json.loads(ticket.payload) if approved else None
