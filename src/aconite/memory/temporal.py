"""第 13 周 · 时态记忆。"""

# ACN-085 · 双时间事实
# 有效期描述现实何时成立，记录时间描述系统何时得知。统一使用同一时间基准，半开区间避免相邻版本在边界重叠。
from dataclasses import dataclass
from math import exp2


@dataclass(frozen=True)
class Claim:
    owner: str
    relation: str
    value: str
    source: str
    start: int
    recorded: int
    end: int | None = None
    risk: bool = False

    def __post_init__(self):
        if self.end is not None and self.end <= self.start:
            raise ValueError("有效期为空")
        if not all((self.owner, self.relation, self.value, self.source)):
            raise ValueError("缺少必要字段")


# ACN-086 · 历史视图
# 回顾过去的决策时不能引入后来才知道的证据。按用户过滤放在召回与冲突处理之前，避免跨用户混杂。
def as_of(rows: list[Claim], owner: str, effective: int, known: int) -> list[Claim]:
    return [r for r in rows if r.owner == owner and r.recorded <= known
            and r.start <= effective and (r.end is None or effective < r.end)]


# ACN-087 · 冲突保留
# 仅对单值关系做冲突检测。两个同时有效的居住地需要澄清，多个出差目的地可以并存。
def conflicts(rows: list[Claim], exclusive: set[str]) -> dict:
    grouped = {}
    for row in rows:
        if row.relation in exclusive:
            grouped.setdefault((row.owner, row.relation), set()).add(row.value)
    return {k: values for k, values in grouped.items() if len(values) > 1}


# ACN-088 · 记忆整合
# 相同事实只需展示一次，但每个出处要保留。先按时间筛选再合并，否则历史声明可能被当作当前证据。
def consolidate(rows: list[Claim]) -> dict:
    grouped = {}
    for row in rows:
        key = (row.owner, row.relation, row.value, row.risk)
        grouped.setdefault(key, set()).add(row.source)
    return grouped


# ACN-089 · 衰减与必读
# 半衰期控制普通记忆的排序权重，不改变事实有效期。高风险记录单独返回，不能依赖较高分数碰巧进入前几名。
def prioritize(rows: list[Claim], now: int, half_life: float, k: int):
    if half_life <= 0 or k < 0:
        raise ValueError("参数超出范围")
    required = [r for r in rows if r.risk]
    optional = [(exp2(-max(0, now - r.recorded) / half_life), r) for r in rows if not r.risk]
    return required, sorted(optional, key=lambda pair: -pair[0])[:k]


# ACN-090 · 来源隔离
# 可信来源由应用维护。可疑记录进入待核查集合，不能被自动编入系统指令，未核实的风险也需要提示人工查看。
def partition(rows: list[Claim], trusted: set[tuple[str, str]]):
    accepted, pending = [], []
    for row in rows:
        bucket = accepted if (row.owner, row.source) in trusted else pending
        bucket.append(row)
    return accepted, pending


# ACN-091 · 主动遗忘
# 移除指定用户来源并列出受影响的关系供重建。此操作只清理当前投影，原始库、向量索引和备份需独立执行保留策略。
def withdraw(rows: list[Claim], owner: str, source: str):
    removed = {r for r in rows if r.owner == owner and r.source == source}
    return [r for r in rows if r not in removed], {r.relation for r in removed}
