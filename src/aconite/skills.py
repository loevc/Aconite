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


# ACN-108 · 元数据发现
# 候选发现只返回摘要与版本。关键词匹配是简单路由，漏召回时允许调用方修改查询，不能自动扩大可见范围。
def discover(catalog: dict, visible: set, query: str, k: int = 3):
    if k < 0:
        raise ValueError("候选数不能为负")
    matches = []
    for key in sorted(visible & catalog.keys()):
        skill = catalog[key]
        score = sum(word.casefold() in query.casefold() for word in set(skill.keywords) if word)
        if score:
            matches.append((score, key, skill.summary))
    return sorted(matches, key=lambda row: -row[0])[:k]


# ACN-109 · 依赖版本
# 按固定版本展开依赖并检查所有下游技能。限制数量以约束递归引入的成本，循环依赖在生成步骤前拒绝。
def resolve(catalog: dict, root: tuple, visible: set, limit: int = 12) -> list[Skill]:
    todo, graph = [root], {}
    while todo:
        key = todo.pop()
        if key in graph:
            continue
        if key not in visible or key not in catalog:
            raise PermissionError("依赖不可见")
        if len(graph) >= limit:
            raise ValueError("依赖过多")
        graph[key] = catalog[key].dependencies
        todo.extend(graph[key])
    return [catalog[key] for key in TopologicalSorter(graph).static_order()]


# ACN-110 · 权限预检
# 主技能所需权限可能少于依赖。合并后与当前任务能力做差集，结果仅供解释，不能代替每次执行时的实时授权。
def missing(skills: list[Skill], allowed: frozenset[str]) -> set[str]:
    return {tool for skill in skills for tool in skill.needs} - allowed


# ACN-111 · 延迟加载
# 按依赖顺序加载全文。不能只截取前几步，因为最后一步可能约束写入或要求人工复核。
def instructions(skills: list[Skill], allowed: frozenset[str], limit: int) -> str:
    if missing(skills, allowed):
        raise PermissionError("任务权限不足")
    parts = []
    for s in skills:
        parts.append(f"[{s.name}@{s.version}]")
        parts.extend(f"{i}. {step}" for i, step in enumerate(s.steps, 1))
    text = "\n".join(parts)
    if len(text) > limit:
        raise ValueError("完整技能超出字符预算")
    return text


# ACN-112 · 激活记录
# 返回解析后的版本集合，避免复盘时误读最新版。调用方仍须把步骤当成参考材料，不允许技能覆盖系统策略。
def activate(catalog: dict, root: tuple, visible: set, allowed: frozenset[str], limit: int):
    ordered = resolve(catalog, root, visible)
    if len({s.name for s in ordered}) != len(ordered):
        raise ValueError("依赖请求了同一技能的多个版本")
    return tuple(s.key for s in ordered), instructions(ordered, allowed, limit)
