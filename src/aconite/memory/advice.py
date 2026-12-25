"""ACN-014 风险回顾。只展示已记录的声明，不生成饮食建议或安全结论。"""

from dataclasses import dataclass

from ..facts import supported
from .current import current
from .journal import Journal, Record
from .search import search


@dataclass(frozen=True)
class Review:
    matches: tuple[Record, ...]
    constraints: tuple[Record, ...]
    conflicts: tuple[str, ...]


def review(journal: Journal, question: str, k: int = 1) -> Review:
    """同一快照中分别计算可选召回和必读约束，后者不消耗 Top-K 名额。"""
    profile = current(journal.records())
    hits = search(profile, question, k)
    liked = {r.fact.item for r in profile.preferences if r.fact.kind == "like"}
    overlaps = tuple(r.fact.item for r in profile.allergies if r.fact.item in liked)
    return Review(tuple(h.record for h in hits), profile.allergies, overlaps)


def preference_story() -> Review:
    """把前三个阶段串成一个可阅读的故事。规则编码只涵盖课程中的有限句式。"""
    with Journal(":memory:", "reader") as journal:
        for text in ("我不喜欢香菜", "我对香菜过敏", "我现在喜欢香菜", "我喜欢花生"):
            message = journal.append("notes", text)
            journal.project(message.id, supported(text))
        # 问题只提花生，仍需暴露与香菜有关的约束及其原文引用。
        return review(journal, "我喜欢花生吗？")


if __name__ == "__main__":
    print(preference_story())
