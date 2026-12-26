"""在已隔离的诊断笔记上比较不同检索路径。"""

from dataclasses import dataclass
from math import isfinite
from statistics import fmean

from .memory import Citation, Note, recall, render_quotes
from .planning import DIAGNOSIS, execute
from .runtime import Policies


Vector = tuple[float, ...]
# 手工标注的三个概念维度依次为存储、日志、运行状态。
VECTORS = {"m1": (1., 0., 0.), "m4": (3., 4., 0.), "m5": (0., 0., 1.)}
TAGS = {"m1": ("disk",), "m4": ("logs",), "m5": ("status",)}


@dataclass(frozen=True)
class Span:
    key: str
    start: int
    end: int


@dataclass(frozen=True)
class Scores:
    precision: float
    recall: float
    reciprocal_rank: float


@dataclass(frozen=True)
class Query:
    text: str
    vector: Vector
    relevant: frozenset[str]


QUERIES = (
    Query("storage full", (1., 0., 0.), frozenset({"m1", "m4"})),
    Query("storage logs", (3., 1., 0.), frozenset({"m1", "m4"})),
    Query("running", (0., 0., 1.), frozenset({"m5"})),
    # 故意加入一个向量偏向磁盘的日志查询，观察首屏误排。
    Query("logs", (4., 1., 0.), frozenset({"m4"})),
)
CASES = {
    "plan-storage": (2, 3, 4, 8, 9, 12, 13, 15, 54, 55, 58),
    "plan-logs": (2, 3, 4, 8, 9, 12, 13, 15, 54, 55, 58),
    "extract": (8, 9, 10, 54, 55, 57), "foreign-span": (8, 9, 10, 54, 55, 57),
    "eval-one": (8, 9, 54, 55, 56), "eval-two": (8, 9, 54, 55, 56),
    "semantic": (8, 54), "synonym": (8, 9, 54),
    "fusion": (8, 9, 54, 55), "fusion-one": (8, 9, 54, 55),
}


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


def validate(keys: tuple[str, ...], allowed: set[str], k: int, label: str):
    if (type(keys) is not tuple or len(keys) > k
            or any(type(key) is not str or key not in allowed for key in keys)
            or len(set(keys)) != len(keys)):
        raise ValueError(f"{label}结果越界或重复")


def keywords(policy: Policies, notes: tuple[Note, ...], query: Query) -> tuple[str, ...]:
    if policy.rank is None:
        raise ValueError("关键词召回需要 LAB-09")
    lexical = policy.rank(notes, query.text, len(notes))
    validate(lexical, {n.key for n in notes}, len(notes), "关键词")
    return lexical


def combine(policy: Policies, lexical: tuple[str, ...], dense: tuple[str, ...], k: int):
    if policy.fuse is None:
        raise ValueError("排名融合需要 LAB-55")
    keys = policy.fuse(lexical, dense, k, 60)
    validate(keys, set(lexical) | set(dense), k, "融合")
    return keys


def evaluate(policy: Policies, notes: tuple[Note, ...], k: int) -> tuple[str, ...]:
    if policy.measure is None:
        raise ValueError("检索评估需要 LAB-56")
    scores = {"关键词": [], "向量": [], "融合": []}
    lines = []
    for query in QUERIES:
        dense = semantic(policy, notes, query)
        lexical = keywords(policy, notes, query)
        fused = combine(policy, lexical, dense, k)
        lines.append(f"{query.text} 标注 {sorted(query.relevant)}")
        for label, keys in (("关键词", lexical), ("向量", dense), ("融合", fused)):
            metric = policy.measure(keys, query.relevant, k)
            if not isinstance(metric, Scores):
                raise ValueError("评估结果类型错误")
            scores[label].append(metric)
            lines.append(f"  {label} {keys[:k]}，RR {metric.reciprocal_rank:.3f}")
    for label, rows in scores.items():
        lines.append(f"{label} P@{k} {fmean(r.precision for r in rows):.3f}，"
                     f"R@{k} {fmean(r.recall for r in rows):.3f}，"
                     f"MRR@{k} {fmean(r.reciprocal_rank for r in rows):.3f}")
    return tuple(lines)


def extract(policy: Policies, notes: tuple[Note, ...], spans: tuple[Span, ...]) -> str:
    if policy.spans is None or policy.cite is None:
        raise ValueError("摘录需要 LAB-10、57")
    by_id = {note.key: note.text for note in notes}
    try:
        merged = policy.spans(notes, spans)
    except ValueError:
        return "摘录被拒绝"
    claims = []
    for span in merged:
        text = by_id.get(span.key)
        if (text is None or type(span.start) is not int or type(span.end) is not int
                or not 0 <= span.start < span.end <= len(text)):
            return "摘录被拒绝"
        claims.append(Citation(span.key, text[span.start:span.end]))
    return render_quotes(policy, notes, tuple(claims))


def prioritize(policy: Policies, fused: tuple[str, ...]) -> tuple[str, ...]:
    if policy.boost is None:
        raise ValueError("证据加权需要 LAB-58")
    allowed = frozenset(step.name for step in DIAGNOSIS)
    tags = {key: TAGS[key] for key in fused if key in TAGS}
    scores = policy.boost(fused, tags, allowed)
    if (type(scores) is not dict or scores.keys() != allowed
            or any(type(value) is not int or value < 0 for value in scores.values())):
        raise ValueError("分值表不得改变工具范围")
    state = execute(policy, DIAGNOSIS, limit=2, scores=scores)
    return (f"实际调用 {state.attempts}", f"现场观察 {state.events}", state.result)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    notes = recall(policy, "lin", "db")
    if case in ("eval-one", "eval-two"):
        return evaluate(policy, notes, 1 if case == "eval-one" else 2)
    query = QUERIES[0] if case in ("semantic", "synonym", "plan-storage") else QUERIES[1]
    dense = semantic(policy, notes, query)
    lines = (f"查询 {query.text}", f"向量召回 {dense}")
    if case == "semantic":
        return lines
    lexical = keywords(policy, notes, query)
    lines += (f"关键词召回 {lexical}",)
    if case == "synonym":
        return lines
    fused = combine(policy, lexical, dense, 1 if case == "fusion-one" else 2)
    lines += (f"融合结果 {fused}",)
    if case in ("plan-storage", "plan-logs"):
        return lines + prioritize(policy, fused)
    if case in ("extract", "foreign-span"):
        by_id = {n.key: n for n in notes}
        selected = tuple(by_id[key] for key in fused)
        spans = (Span("m1", 5, 10), Span("m4", 0, 6), Span("m4", 5, 9))
        if case == "foreign-span":
            spans += (Span("m5", 0, 6),)
        lines += (extract(policy, selected, spans),)
    return lines
