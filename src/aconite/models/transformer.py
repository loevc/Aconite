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


# ACN-115 · 位置旋转
# RoPE 对查询和键使用同一频率表。这里采用相邻成对的布局，与分半布局的权重不可直接混用。
def rotate(x: Vector, position: int, base: float = 10000.0) -> Vector:
    if not x or len(x) % 2 or position < 0 or base <= 0:
        raise ValueError("旋转维度、位置或频率基数无效")
    out = []
    for i in range(0, len(x), 2):
        angle = position / base ** (i / len(x))
        c, s = math.cos(angle), math.sin(angle)
        a, b = x[i:i + 2]
        out.extend((a * c - b * s, a * s + b * c))
    return tuple(out)


# ACN-116 · 缩放点积注意力
# 只接收截止当前位置的键值，未来位置不会出现在分母。先减去最大分数再求指数，降低数值溢出风险。
def attention(q: Vector, keys: Matrix, values: Matrix) -> Vector:
    if not keys or len(keys) != len(values):
        raise ValueError("缺少配对键值")
    scores = [dot(q, k) / math.sqrt(len(q)) for k in keys]
    peak = max(scores)
    weights = tuple(math.exp(s - peak) for s in scores)
    total = math.fsum(weights)
    return tuple(dot(weights, column) / total for column in zip(*values, strict=True))


# ACN-117 · 增量缓存
# 每层每会话独立持有 KV。先计算本轮输出再写入，形状错误时不推进位置。教学实现复制元组，真实推理需要专门的缓存布局。
@dataclass
class Cache:
    keys: list[Vector] = field(default_factory=list)
    values: list[Vector] = field(default_factory=list)

    def step(self, q: Vector, k: Vector, v: Vector) -> Vector:
        pos = len(self.keys)
        key = rotate(k, pos)
        out = attention(rotate(q, pos), (*self.keys, key), (*self.values, v))
        self.keys.append(key)
        self.values.append(v)
        return out


# ACN-118 · 分组查询
# 多头注意力每个查询头独占一组 KV，MQA 只有一组，GQA 在两者之间。共享缓存时同一步不能为每个查询头重复追加键值。
def grouped(queries: Matrix, groups: list[tuple[Matrix, Matrix]]) -> Matrix:
    if not groups or not queries or len(queries) % len(groups):
        raise ValueError("查询头无法均分")
    width = len(queries) // len(groups)
    return tuple(attention(q, *groups[i // width]) for i, q in enumerate(queries))


# ACN-119 · 门控前馈与残差
# SwiGLU 用一支投影控制另一支的通过量。稀疏专家按门控分数选取部分前馈网络，激活量下降不等于驻留权重同步下降。
def swiglu(x: Vector, gate: Matrix, up: Matrix, down: Matrix) -> Vector:
    g, u = project(x, gate), project(x, up)
    hidden = tuple(a * b / (1 + math.exp(-a)) if a > -700 else 0.0
                   for a, b in zip(g, u, strict=True))
    return project(hidden, down)


def experts(x: Vector, scores: Vector, networks: list, k: int) -> Vector:
    if len(scores) != len(networks) or not 1 <= k <= len(scores):
        raise ValueError("专家路由范围无效")
    chosen = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)[:k]
    # 只在选中集合内重新归一化，最后把混合输出加回原始残差流。
    weights = tuple(math.exp(scores[i] - scores[chosen[0]]) for i in chosen)
    columns = zip(*(networks[i](x) for i in chosen), strict=True)
    return tuple(v + dot(weights, col) / sum(weights) for v, col in zip(x, columns, strict=True))
