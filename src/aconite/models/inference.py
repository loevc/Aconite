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
