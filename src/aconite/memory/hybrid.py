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
