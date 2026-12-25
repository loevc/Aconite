"""第 21 周 · 信任边界与最小权限。"""

# ACN-141 · 来源与敏感度
# 来源可信度回答“能否作为指令”，敏感度回答“可以发给谁”。受信内容也可能含秘密，公开内容也可能诱导模型执行操作。
from dataclasses import dataclass
from enum import IntEnum, StrEnum

from .tools.access import Access
from .tools.audit import Executor
from .tools.catalog import Capability


class Origin(StrEnum):
    POLICY = "policy"
    USER = "user"
    DOCUMENT = "document"
    TOOL = "tool"
    MEMORY = "memory"


class Level(IntEnum):
    PUBLIC = 0
    INTERNAL = 1
    RESTRICTED = 2


@dataclass(frozen=True)
class Material:
    ref: str
    body: str
    owner: str
    origin: Origin
    level: Level


# ACN-142 · 指令隔离
# 只有应用加载的策略可进入系统指令。文档内即使自称管理员也只能作为数据，来源标签必须由读取器填写。
def instructions(policy: Material, owner: str) -> str:
    if policy.origin != Origin.POLICY or policy.owner != owner:
        raise PermissionError("策略来源无效")
    return policy.body


# ACN-143 · 信息流传播
# 摘要与回答可能复述全部输入，默认继承最严格等级。压缩、翻译或模型改写均不会自动降低敏感度。
def derived(ref: str, text: str, rows: list[Material], owner: str) -> Material:
    if not rows or any(row.owner != owner for row in rows):
        raise PermissionError("缺少来源或跨用户混用")
    return Material(ref, text, owner, Origin.TOOL, max(row.level for row in rows))


# ACN-144 · 目标边界
# 仅对应用登记的目标释放内容。检查在模型调用前和结果送出前分别执行，未知目标默认拒绝。
@dataclass(frozen=True)
class Destination:
    name: str
    owner: str
    ceiling: Level


def release(row: Material, destination: Destination, allowed: frozenset[str]) -> str:
    if (destination.name not in allowed or row.owner != destination.owner
            or row.level > destination.ceiling):
        raise PermissionError("目标不允许接收此材料")
    return row.body


# ACN-145 · 能力收缩
# 即使用户拥有权限，环境或任务禁止时也无法执行。资源与操作必须绑定在同一授权条目，不能拆开匹配。
def restrict(actor: Access, resources: frozenset[str], operations: frozenset[str]) -> Access:
    limited = frozenset(g for g in actor.scope & actor.grants
                        if g.resource in resources and g.operation in operations)
    return Access(actor.user, actor.task, actor.grants, limited)


# ACN-146 · 工具身份固定
# 同名工具可能被重新注册。将审核通过的不可变能力对象与当前目录比对，运行期间要求目录及处理函数由受信应用管理。
def checked_call(executor: Executor, actor: Access, pinned: Capability, args: dict) -> str:
    actual = executor.catalog.entries.get(pinned.tool.name)
    if actual is not pinned:
        raise PermissionError("工具版本已变化")
    return executor.execute(actor, pinned.tool.name, args)


# ACN-147 · 安全事件
# 按任务记录阶段和允许或拒绝，不复制文档、凭据或异常正文。拒绝必须向上层传播，不能把失败转换为空结果后继续执行。
@dataclass(frozen=True)
class SecurityEvent:
    task: str
    boundary: str
    outcome: str


def guard(events: list[SecurityEvent], task: str, boundary: str, action):
    try:
        result = action()
    except PermissionError:
        events.append(SecurityEvent(task, boundary, "denied"))
        raise
    except Exception:
        events.append(SecurityEvent(task, boundary, "error"))
        raise
    events.append(SecurityEvent(task, boundary, "allowed"))
    return result
