"""第 15 周 · 知识图谱与实体消歧。"""

# ACN-099 · 实体标识
# 实体 ID 在所属用户内唯一，类型区分同名人员、项目和地点。名称改变时保留标识，避免已有关系失效。
from dataclasses import dataclass
from collections import deque
from unicodedata import normalize


@dataclass(frozen=True)
class Entity:
    key: str
    owner: str
    kind: str
    aliases: tuple[str, ...]
