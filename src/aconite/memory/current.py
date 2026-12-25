"""ACN-010 从有序记录构建当前视图。更新视图永远不删除来源。"""

from collections.abc import Iterable
from dataclasses import dataclass

from .journal import Record


@dataclass(frozen=True)
class Profile:
    preferences: tuple[Record, ...]
    allergies: tuple[Record, ...]

    def active(self) -> tuple[Record, ...]:
        return self.preferences + self.allergies


def current(records: Iterable[Record]) -> Profile:
    """输入必须来自同一个用户的 Journal。顺序以消息 ID 和分句位置决定。"""
    preferences = {}
    allergies = {}
    for row in sorted(records, key=lambda r: (r.message_id, r.position)):
        fact = row.fact
        # 喜好和风险使用不同的键空间。喜欢某种食物不能解除过敏约束。
        if fact.kind == "allergy":
            allergies[fact.item] = row
        elif fact.kind in {"like", "dislike"}:
            preferences[fact.item] = row
        else:
            raise ValueError("未知事实类型，不能套用最新优先规则")
    return Profile(tuple(preferences.values()), tuple(allergies.values()))
