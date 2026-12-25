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
