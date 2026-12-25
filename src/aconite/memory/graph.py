"""第 15 周 · 知识图谱与实体消歧。"""

# ACN-099 · 实体标识
# 实体 ID 在所属用户内唯一，类型区分同名人员、项目和地点。名称改变时保留标识，避免已有关系失效。
from dataclasses import dataclass
from collections import deque
from unicodedata import normalize


@dataclass(frozen=True)
class Entity:
    key: str
    owner: str
    kind: str
    aliases: tuple[str, ...]


# ACN-100 · 名称归一化
# 统一大小写和兼容字符只用于查找候选。规范化可能让不同原文碰撞，因此保留原始名称，不自动合并实体。
def canonical(name: str) -> str:
    token = normalize("NFKC", name).casefold().strip()
    if not token:
        raise ValueError("别名为空")
    return token


# ACN-101 · 消歧
# 按用户、类型和别名共同定位。找不到与同名冲突需要不同的后续处理，不能依赖列表顺序猜测。
def resolve(nodes: list[Entity], owner: str, kind: str, alias: str) -> Entity:
    wanted = canonical(alias)
    candidates = [n for n in nodes if (n.owner, n.kind) == (owner, kind)
                  and wanted in {canonical(a) for a in n.aliases}]
    if not candidates:
        raise LookupError("未命中")
    if len(candidates) > 1:
        raise ValueError("需要澄清同名实体")
    return candidates[0]


# ACN-102 · 关系证据
# 关系有方向、来源和有效期。查询时必须保留方向，工作于某机构不意味着代表该机构发言。
@dataclass(frozen=True)
class Edge:
    owner: str
    subject: str
    predicate: str
    target: str
    source: str
    start: int
    end: int | None = None

    def active(self, at: int) -> bool:
        return self.start <= at and (self.end is None or at < self.end)


# ACN-103 · 邻接视图
# 只为可见的实体和许可来源建立边。过滤发生在遍历前，防止利用隐藏节点推断关系。
def adjacency(nodes: list[Entity], edges: list[Edge], owner: str, sources: set[str], at: int):
    keys = [n.key for n in nodes if n.owner == owner]
    graph = {key: [] for key in keys}
    if len(graph) != len(keys):
        raise ValueError("同一用户下的实体编号重复")
    for edge in edges:
        if edge.owner == owner and edge.source in sources and edge.active(at):
            if edge.subject in graph and edge.target in graph:
                graph[edge.subject].append(edge)
    return graph


# ACN-104 · 有界路径
# 广度优先搜索按边数找一条短路径，访问集合避免环。最短路径不一定最可信，限制深度也可能漏掉远距离关系。
def path(graph: dict[str, list[Edge]], start: str, end: str, depth: int = 3):
    if depth < 0 or start not in graph or end not in graph:
        raise ValueError("查询边界无效")
    queue = deque([(start, ())])
    seen = {start}
    while queue:
        node, route = queue.popleft()
        if node == end:
            return route
        if len(route) >= depth:
            continue
        for edge in graph[node]:
            if edge.target not in seen:
                seen.add(edge.target)
                queue.append((edge.target, route + (edge,)))
    return None


# ACN-105 · 解释路径
# 空路径代表起点与终点相同，找不到路径仅表明当前范围没有证据。逐边呈现来源，不能自动把多跳关系当成传递事实。
def explain(route: tuple[Edge, ...] | None) -> str:
    if route is None:
        return "在可见范围和深度内未找到路径"
    if not route:
        return "同一实体"
    return "\n".join(f"{e.subject} -{e.predicate}-> {e.target} [{e.source}]" for e in route)
