"""第 17 周 · Transformer 内部机制。"""

# ACN-113 · 向量与投影
# 约定权重每行对应一个输出维度。维度不相同时拒绝计算，避免普通 zip 静默截断导致注意力分数看似合理。
import math
from dataclasses import dataclass, field

Vector = tuple[float, ...]
Matrix = tuple[Vector, ...]


def dot(a: Vector, b: Vector) -> float:
    if not a:
        raise ValueError("空向量")
    return math.fsum(x * y for x, y in zip(a, b, strict=True))


def project(x: Vector, weights: Matrix) -> Vector:
    return tuple(dot(row, x) for row in weights)


# ACN-114 · 均方根归一化
# RMSNorm 按单个位置的隐藏维度计算尺度，不减均值。分母加入正数防止零向量导致除零。
def rms(x: Vector, gain: Vector, eps: float = 1e-6) -> Vector:
    if eps <= 0:
        raise ValueError("需要正的稳定项")
    scale = math.sqrt(dot(x, x) / len(x) + eps)
    return tuple(v / scale * g for v, g in zip(x, gain, strict=True))
