"""第 5 周 · 上下文工程。"""

# ACN-029 · 材料与来源
# 把来源编号、内容和优先级放在一起。相同文字可能来自不同权限域，去重前必须保留出处。
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
import json


@dataclass(frozen=True)
class Fragment:
    ref: str
    text: str
    priority: int = 0
    required: bool = False

    def __post_init__(self):
        if not self.ref.strip() or not self.text.strip():
            raise ValueError("来源与内容均不能为空")
