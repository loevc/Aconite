"""ACN-016 发现与执行分别计数。即使候选非空，证据不足也可主动扩大搜索范围。"""

from dataclasses import dataclass, field

from .catalog import Catalog


@dataclass
class Discovery:
    catalog: Catalog
    visible: frozenset[str]
    priority: tuple[str, ...]
    budget: int = 3
    visited: list[str] = field(default_factory=list, init=False)

    @property
    def candidates(self) -> frozenset[str]:
        return self.catalog.select(set(self.visited), self.visible)

    def expand(self, hint: str | None = None) -> frozenset[str]:
        """提示只能调整既定领域的顺序，空结果也消耗预算，避免无限探测。"""
        if len(self.visited) >= self.budget:
            raise LookupError("发现预算耗尽")
        remaining = [d for d in self.priority if d not in self.visited]
        if not remaining:
            raise LookupError("没有剩余领域")
        chosen = hint if hint in remaining else remaining[0]
        self.visited.append(chosen)
        return self.candidates
