"""在已隔离的诊断笔记上比较不同检索路径。"""

from dataclasses import dataclass
from math import isfinite

from .memory import Note, recall
from .runtime import Policies


Vector = tuple[float, ...]
# 手工标注的三个概念维度依次为存储、日志、运行状态。
VECTORS = {"m1": (1., 0., 0.), "m4": (3., 4., 0.), "m5": (0., 0., 1.)}


@dataclass(frozen=True)
class Query:
    text: str
    vector: Vector
    relevant: frozenset[str]


QUERIES = (
    Query("storage full", (1., 0., 0.), frozenset({"m1", "m4"})),
    Query("storage logs", (2., 1., 0.), frozenset({"m1", "m4"})),
    Query("running", (0., 0., 1.), frozenset({"m5"})),
)
CASES = {"semantic": (8, 54), "synonym": (8, 9, 54)}


def semantic(policy: Policies, notes: tuple[Note, ...], query: Query) -> tuple[str, ...]:
    if policy.cosine is None:
        raise ValueError("向量召回需要 LAB-54")
    scores = []
    for note in notes:
        score = policy.cosine(query.vector, VECTORS[note.key])
        if type(score) not in (int, float) or not isfinite(score) or abs(score) > 1.000000001:
            raise ValueError("无效的相似度")
        if score > 0:
            scores.append((note.key, score))
    scores.sort(key=lambda item: item[1], reverse=True)
    return tuple(key for key, _ in scores)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    notes = recall(policy, "lin", "db")
    query = QUERIES[0]
    dense = semantic(policy, notes, query)
    lines = (f"查询 {query.text}", f"向量召回 {dense}")
    if case == "semantic":
        return lines
    if policy.rank is None:
        raise ValueError("关键词召回需要 LAB-09")
    lexical = policy.rank(notes, query.text, len(notes))
    if type(lexical) is not tuple or any(key not in {n.key for n in notes} for key in lexical):
        raise ValueError("关键词结果越界")
    return lines + (f"关键词召回 {lexical}",)
