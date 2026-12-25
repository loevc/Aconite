"""第 14 周 · 混合检索与重排序。"""

# ACN-092 · 原文定位
# 切分时保留文档版本和字符区间，重叠窗口减少跨边界的信息损失。检查步幅避免重叠量等于窗口造成死循环。
from dataclasses import dataclass
import re

from .embedding import Encoder, concepts, cosine


@dataclass(frozen=True)
class Chunk:
    document: str
    revision: int
    start: int
    text: str

    @property
    def ref(self):
        return self.document, self.revision, self.start, self.start + len(self.text)


def split(document: str, revision: int, text: str, width: int = 400, overlap: int = 60):
    if not 0 <= overlap < width:
        raise ValueError("重叠必须小于窗口")
    for start in range(0, len(text), width - overlap):
        yield Chunk(document, revision, start, text[start:start + width])
        if start + width >= len(text):
            break


# ACN-093 · 关键词召回
# 中文按字和相邻双字建立词项，英文保留完整标识符。短词命中可能误报，所以只用于构造候选。
def terms(text: str) -> set[str]:
    words = set(re.findall(r"[a-z0-9_]+", text.lower()))
    for run in re.findall(r"[\u4e00-\u9fff]+", text):
        words.update(run)
        words.update(run[i:i + 2] for i in range(len(run) - 1))
    return words


def lexical(query: str, rows: list[Chunk]) -> list[Chunk]:
    keys = terms(query)
    scored = [(len(terms(c.text) & keys), c) for c in rows]
    return [c for score, c in sorted(scored, key=lambda x: -x[0]) if score]


# ACN-094 · 向量候选
# 复用第 11 天的编码器。查询与文档必须来自同一个向量空间，默认手写概念表只覆盖有限词汇。
def semantic(query: str, rows: list[Chunk], encode: Encoder) -> list[Chunk]:
    vector = encode(query)
    scored = [(cosine(vector, encode(c.text)), c) for c in rows]
    return [c for score, c in sorted(scored, key=lambda x: -x[0]) if score > 0]


# ACN-095 · 倒数排名融合
# 词项数量和余弦分数的量纲不同。使用倒数排名累加多路证据，每个通道对同一片段最多贡献一次。
def fuse(*channels: list[Chunk], offset: int = 60) -> list[Chunk]:
    if offset < 0:
        raise ValueError("偏移不能为负")
    scores = {}
    for channel in channels:
        for rank, row in enumerate(dict.fromkeys(channel), 1):
            scores[row] = scores.get(row, 0.0) + 1 / (offset + rank)
    return sorted(scores, key=scores.get, reverse=True)


# ACN-096 · 二次排序
# 只在前若干候选中比较连续短语和查询覆盖率。稳定排序保留融合顺序作为同分依据，此处不额外调用远程模型。
def rerank(query: str, rows: list[Chunk], depth: int = 20) -> list[Chunk]:
    if depth < 1 or not query.strip():
        raise ValueError("需要查询词和正的候选深度")
    keys = terms(query)
    def score(c: Chunk):
        return query.casefold() in c.text.casefold(), len(keys & terms(c.text))
    return sorted(rows[:depth], key=score, reverse=True)


# ACN-097 · 重叠去重
# 同一版本中高度重叠的片段会浪费上下文。按较短片段计算覆盖率，不同文档即使内容相似也保留独立来源。
def overlaps(a: Chunk, b: Chunk) -> bool:
    if a.ref[:2] != b.ref[:2]:
        return False
    shared = min(a.ref[-1], b.ref[-1]) - max(a.start, b.start)
    return shared > min(len(a.text), len(b.text)) / 2


# ACN-098 · 授权检索链
# 先按应用提供的文档及版本白名单隔离，再调用编码器。最终附上精确引用，模型只能使用当前返回集合中的编号。
def retrieve(query: str, rows: list[Chunk], allowed: set[tuple[str, int]],
             encode: Encoder = concepts, k: int = 4) -> list[Chunk]:
    if not query.strip() or k < 0:
        raise ValueError("无效检索请求")
    visible = [c for c in rows if c.ref[:2] in allowed]
    if not visible or not k:
        return []
    pool = fuse(lexical(query, visible), semantic(query, visible, encode))
    selected = []
    for row in rerank(query, pool, max(k, 20)):
        if not any(overlaps(row, prior) for prior in selected):
            selected.append(row)
        if len(selected) == k:
            break
    return selected
