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


# ACN-100 · 名称归一化
# 统一大小写和兼容字符只用于查找候选。规范化可能让不同原文碰撞，因此保留原始名称，不自动合并实体。
def canonical(name: str) -> str:
    token = normalize("NFKC", name).casefold().strip()
    if not token:
        raise ValueError("别名为空")
    return token
