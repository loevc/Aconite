"""ACN-015 给工具加领域和能力标签。模型看见的候选与实际授权是两道边界。"""

import json
from dataclasses import dataclass

from .registry import Registry, Tool


@dataclass(frozen=True)
class Capability:
    tool: Tool
    domain: str
    resource: str
    operation: str = "read"
    sensitive: bool = False


class Catalog:
    """资源由注册端固定。动态目标参数必须另做资源解析，不能套用固定授权。"""

    def __init__(self, *entries: Capability):
        self.registry = Registry(*(entry.tool for entry in entries))
        self.entries = {entry.tool.name: entry for entry in entries}

    def select(self, domains: set[str], visible: frozenset[str]) -> frozenset[str]:
        return frozenset(name for name, entry in self.entries.items()
                         if name in visible and entry.domain in domains)

    def cost(self, names: frozenset[str]) -> int:
        """相同序列化格式下比较描述字符数，不能直接折算成模型 Token。"""
        descriptions = self.registry.describe(names)
        return len(json.dumps(descriptions, ensure_ascii=False, separators=(",", ":")))
