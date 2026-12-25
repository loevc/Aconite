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
