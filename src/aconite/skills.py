"""第 16 周 · 技能发现与按需加载。"""

# ACN-106 · 技能清单
# 技能记录目标、触发提示、所需能力和步骤。声明与执行器分开，模型只能读取指导文本，不能在加载时运行任意脚本。
from dataclasses import dataclass
from graphlib import TopologicalSorter


@dataclass(frozen=True)
class Skill:
    name: str
    version: int
    summary: str
    keywords: tuple[str, ...]
    needs: frozenset[str]
    steps: tuple[str, ...]
    dependencies: tuple[tuple[str, int], ...] = ()

    @property
    def key(self):
        return self.name, self.version
