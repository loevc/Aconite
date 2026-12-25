"""第 18 周 · 推理性能与显存预算。"""

# ACN-120 · 权重空间
# 参数位宽乘以数量只给出紧密存储的下界。量化分组需要附加尺度，低位宽并不意味着所有张量都同样压缩。
from dataclasses import dataclass
from math import ceil
from statistics import mean

GIB = 1024 ** 3


def weight_bytes(parameters: int, bits: int, group: int = 128, metadata: int = 0) -> int:
    if min(parameters, bits, group) <= 0 or metadata < 0:
        raise ValueError("无效的权重规格")
    return (parameters * bits + 7) // 8 + (parameters + group - 1) // group * metadata


# ACN-121 · KV 斜率
# 每层同时保存键和值。GQA 按 KV 头数计量，错用查询头数会高估显存，滑动窗口模型还需按层修改有效长度。
@dataclass(frozen=True)
class Layout:
    layers: int
    kv_heads: int
    head_size: int
    element_bytes: int = 2

    @property
    def per_token(self) -> int:
        if min(self.layers, self.kv_heads, self.head_size, self.element_bytes) <= 0:
            raise ValueError("无效的缓存形状")
        return 2 * self.layers * self.kv_heads * self.head_size * self.element_bytes


# ACN-122 · 页式缓存
# 分页按块申请。先分别向上取整再求和，才能反映多条短请求的尾页浪费。这里暂不共享跨请求页面。
def pages(lengths: list[int], block: int) -> tuple[int, int]:
    if block <= 0 or any(n < 0 for n in lengths):
        raise ValueError("页大小或长度无效")
    allocated = sum((n + block - 1) // block for n in lengths)
    return allocated, allocated * block - sum(lengths)


# ACN-123 · 显存准入
# 从总显存扣除驻留权重和工作区再计算容量。CPU 卸载节省空间但会引入搬运成本，超出总量时应拒绝。
def capacity(layout: Layout, weights: int, scratch: int, total: int = 16 * GIB,
             offloaded: int = 0) -> int:
    if not 0 <= offloaded <= weights or scratch < 0 or total <= 0:
        raise ValueError("显存参数无效")
    remaining = total - (weights - offloaded) - scratch
    if remaining < 0:
        raise MemoryError("权重与工作区无法同时驻留")
    return remaining // layout.per_token


# ACN-124 · 前缀共享
# 逐 Token 比较到首个不同位置，仅共享完整块。调用方必须先隔离用户、模型、适配器和位置配置，避免跨边界共享。
def prefix(a: list[int], b: list[int], block: int) -> int:
    if block <= 0:
        raise ValueError("块大小必须为正")
    common = 0
    for x, y in zip(a, b):
        if x != y:
            break
        common += 1
    return common // block * block


# ACN-125 · 持续批处理
# 调度轮次之间移除已完成请求，再为等待队列预留整页。严格先进先出可能让大请求阻塞后面的小请求。
def admit(active: list[int], waiting: list[int], slots: int, block: int) -> int:
    used, _ = pages(active, block)
    if used * block > slots:
        raise MemoryError("活动缓存已超限")
    for index, length in enumerate(waiting):
        needed, _ = pages([length], block)
        if (used + needed) * block > slots:
            return index
        used += needed
    return len(waiting)


# ACN-126 · 性能口径
# 并发吞吐使用统一墙钟区间，首 Token 延迟按请求记录。推测解码还要观察草稿接受率，接受率本身不能代表端到端加速。
def metrics(first_ms: list[float], outputs: list[int], wall_ms: float,
            drafted: int = 0, accepted: int = 0) -> dict:
    if (not first_ms or len(first_ms) != len(outputs) or wall_ms <= 0
            or min(first_ms) < 0 or min(outputs) < 0 or not 0 <= accepted <= drafted):
        raise ValueError("测量数据不完整")
    ordered = sorted(first_ms)
    return {"mean_ttft_ms": mean(first_ms), "p95_ttft_ms": ordered[ceil(len(ordered) * .95) - 1],
            "tokens_per_second": sum(outputs) * 1000 / wall_ms,
            "acceptance": accepted / drafted if drafted else None}


@dataclass(frozen=True)
class Sampling:
    """保存生成条件供版本比较。不同后端的种子和截断顺序未必具有相同语义。"""
    temperature: float
    top_k: int
    top_p: float
    min_p: float
    repeat_penalty: float
    seed: int
    stop: tuple[str, ...]
    max_tokens: int

    def __post_init__(self):
        if not (0 <= self.temperature and self.top_k >= 0 and 0 < self.top_p <= 1
                and 0 <= self.min_p <= 1 and self.repeat_penalty > 0 and self.max_tokens > 0):
            raise ValueError("采样参数超出课程约定范围")
