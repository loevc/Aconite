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


# ACN-030 · 输出预留
# 先给生成和模板留空间，再讨论能放多少输入。估算值与服务端计数有偏差时应调整余量，不应静默削减输出。
@dataclass(frozen=True)
class Budget:
    window: int
    output: int
    overhead: int = 0

    def available(self) -> int:
        if min(self.output, self.overhead) < 0 or self.window <= self.output + self.overhead:
            raise ValueError("上下文无可用输入空间")
        return self.window - self.output - self.overhead


# ACN-031 · 上下文隔离
# 系统约束只由应用提供。工具文本作为带编号的数据装入用户消息，序列化可以保留边界，但执行授权仍依赖程序。
def messages(system: str, question: str, rows: Iterable[Fragment]) -> list[dict[str, str]]:
    data = {"evidence": [{"ref": r.ref, "text": r.text} for r in rows], "question": question}
    return [{"role": "system", "content": system},
            {"role": "user", "content": json.dumps(data, ensure_ascii=False)}]


# ACN-032 · 稳定排序
# 必读材料在前，同级材料按最近加入优先。不同内容复用同一编号会让引用失真，因此明确拒绝。
def rank(rows: Iterable[Fragment]) -> list[Fragment]:
    items = list(rows)
    if len({r.ref for r in items}) != len(items):
        raise ValueError("重复来源")
    return sorted(reversed(items), key=lambda r: (r.required, r.priority), reverse=True)


# ACN-033 · 有损压缩
# 长记录只取完整首尾行并标明省略。中间可能含关键否定词，必读材料禁止这样裁剪，原件由调用方留存。
def compact(row: Fragment) -> Fragment:
    lines = row.text.splitlines()
    if row.required or len(lines) < 3:
        return row
    short = f"{lines[0]}\n…中间省略，按来源回查…\n{lines[-1]}"
    return replace(row, text=short) if len(short) < len(row.text) else row


# ACN-034 · 预算装箱
# 按实际渲染后的完整消息计量，避免漏算转义和分隔符。贪心策略简单可解释，不能保证总信息价值最大。
Meter = Callable[[list[dict[str, str]]], int]


def build(system: str, question: str, rows: Iterable[Fragment], budget: Budget, measure: Meter):
    limit = budget.available()
    chosen, decisions = [], {}

    def fits(items):
        cost = measure(messages(system, question, items))
        if cost < 0:
            raise ValueError("计量结果无效")
        return cost <= limit

    if not fits([]):
        raise ValueError("基础指令与问题超限")
    for row in rank(rows):
        if fits(chosen + [row]):
            chosen.append(row)
            decisions[row.ref] = "full"
        elif row.required:
            raise ValueError(f"必读材料超限 {row.ref}")
        elif fits(chosen + [compact(row)]):
            chosen.append(compact(row))
            decisions[row.ref] = "short"
        else:
            decisions[row.ref] = "external"
    return messages(system, question, chosen), decisions


# ACN-035 · 渐进披露
# 将需要回看的材料按原编号提回下一轮。引用本身不授予读取权，授权范围必须来自当前任务，重新打包仍受窗口限制。
def restore(ref: str, archive: dict[str, Fragment], allowed: frozenset[str]) -> Fragment:
    if ref not in allowed or ref not in archive:
        raise PermissionError("不可读取此来源")
    row = archive[ref]
    if row.ref != ref:
        raise ValueError("索引与实际来源不一致")
    return replace(row, required=True)
