"""ACN-012 小规模精确扫描。排序只接受当前有效事实，历史冲突不参与竞争。"""

from dataclasses import dataclass

from .current import Profile
from .embedding import Encoder, concepts, cosine
from .journal import Record


@dataclass(frozen=True)
class Hit:
    record: Record
    similarity: float
    exact: bool

    @property
    def score(self) -> float:
        # 词面命中让生僻食物也能入选。加权分数没有概率含义。
        return self.similarity + (0.5 if self.exact else 0.0)


def search(profile: Profile, query: str, k: int = 3, encode: Encoder = concepts) -> list[Hit]:
    if k < 0 or not query.strip():
        raise ValueError("需要非空问题和非负召回数")
    if not k:
        return []
    vector = encode(query)
    hits = []
    for row in profile.active():
        similarity = cosine(vector, encode(row.fact.evidence))
        hit = Hit(row, similarity, row.fact.item in query)
        if hit.exact or similarity > 0:
            hits.append(hit)
    # 同分时优先最近来源，避免数据库遍历顺序影响结果。
    hits.sort(key=lambda h: (h.score, h.record.message_id, h.record.position), reverse=True)
    return hits[:k]
