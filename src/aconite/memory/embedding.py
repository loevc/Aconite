"""ACN-011 两种编码器共用向量接口。语义接近不能推出两个命题一致。"""

import json
import math
from collections.abc import Callable
from http.client import HTTPConnection

Vector = tuple[float, ...]
Encoder = Callable[[str], Vector]

# 每个轴是手写概念，便于观察同义词如何共享坐标。未覆盖的概念没有信号。
CONCEPTS = (
    ("香菜", "芫荽"), ("花生", "落花生"), ("过敏", "风险", "忌口"),
    ("喜欢", "偏好", "爱吃"), ("不喜欢", "讨厌"), ("牛奶", "乳品"),
)


def concepts(text: str) -> Vector:
    return tuple(float(any(word in text for word in group)) for group in CONCEPTS)


def cosine(a: Vector, b: Vector) -> float:
    """先归一化消除长度影响。空信号返回零，相同维度也必须来自同一版本。"""
    if not a or len(a) != len(b) or not all(map(math.isfinite, a + b)):
        raise ValueError("向量为空、非有限或维度不匹配")
    left, right = math.hypot(*a), math.hypot(*b)
    if not left or not right:
        return 0.0
    return math.fsum((x / left) * (y / right) for x, y in zip(a, b))


def ollama_encoder(model: str, host: str = "127.0.0.1", port: int = 11434) -> Encoder:
    """仅显式选择时调用本地嵌入模型。生成模型与嵌入模型的可用性互相独立。"""
    def encode(text: str) -> Vector:
        conn = HTTPConnection(host, port, timeout=30)
        try:
            body = json.dumps({"model": model, "input": text}).encode()
            conn.request("POST", "/api/embed", body, {"Content-Type": "application/json"})
            response = conn.getresponse()
            if response.status != 200:
                raise RuntimeError(f"嵌入请求失败 HTTP {response.status}")
            data = json.load(response)
            vectors = data.get("embeddings") if isinstance(data, dict) else None
            if not isinstance(vectors, list) or len(vectors) != 1:
                raise ValueError("预期收到一个嵌入向量")
            row = vectors[0]
            if not isinstance(row, list) or not row or not all(type(x) in (int, float) for x in row):
                raise ValueError("嵌入元素无效")
            return tuple(map(float, row))
        finally:
            conn.close()

    return encode
