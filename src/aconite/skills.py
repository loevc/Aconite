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


# ACN-107 · 审核登记
# 审核绑定完整不可变快照，不能只核对名字。发布者在相同版本下替换步骤时，旧审核不应继续有效。
def register(catalog: dict, skill: Skill, reviewed: frozenset[Skill]) -> None:
    if skill not in reviewed:
        raise PermissionError("未审核的技能")
    if not skill.name.strip() or not skill.steps or skill.version < 1 or skill.key in catalog:
        raise ValueError("技能描述不完整或版本重复")
    catalog[skill.key] = skill
