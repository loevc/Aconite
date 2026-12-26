"""第 7 周 · 执行可观测性。"""

# ACN-043 · 追踪标识
# 一次任务共享 trace，每段工作单独拥有 span。父编号表示调用关系，不能用时间先后推断因果。
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from time import perf_counter_ns
from uuid import uuid4
import json

from .llm.response import DoneReason


@dataclass
class Span:
    trace: str
    name: str
    parent: str | None
    id: str = field(default_factory=lambda: uuid4().hex)
    elapsed_ms: float | None = None
    status: str = "running"
    tags: dict = field(default_factory=dict)


# ACN-044 · 耗时与异常
# 使用单调时钟计算耗时，异常只留类型并继续向上传递。父级时间含子调用，直接求和会重复统计。
@dataclass
class Trace:
    id: str = field(default_factory=lambda: uuid4().hex)
    spans: list[Span] = field(default_factory=list)

    @contextmanager
    def span(self, name: str, parent: Span | None = None):
        if parent and parent.trace != self.id:
            raise ValueError("父节点不属于本任务")
        row = Span(self.id, name, parent.id if parent else None)
        self.spans.append(row)
        start = perf_counter_ns()
        try:
            yield row
            row.status = "ok"
        except BaseException as exc:
            row.status = type(exc).__name__
            raise
        finally:
            row.elapsed_ms = (perf_counter_ns() - start) / 1_000_000


# ACN-045 · 材料追踪
# 只留由应用分配的来源编号、去留和模板版本。原始文档可能带有敏感信息，按权限回查而不直接复制。
def context_tags(span: Span, revision: int, choices: dict[str, str]) -> None:
    span.tags.update(prompt=revision, sources=dict(choices))


# ACN-046 · 推理统计
# 跨请求比较需注明模型名称。缺失用量保留空值，服务端总耗时与客户端等待分列。
def model_tags(span: Span, response) -> None:
    # 在解析决策和检查交付条件之前留下生成证据。旧适配器缺少原因时保留未知。
    reason = getattr(response, "done_reason", DoneReason.UNKNOWN)
    span.tags.update(model=response.model_name, input=response.input_tokens,
                     output=response.output_tokens, server_ms=response.total_duration_ms,
                     client_ms=response.round_trip_ms,
                     done_reason=reason.value if isinstance(reason, DoneReason) else DoneReason.UNKNOWN.value)


# ACN-047 · 工具关联
# 调用边界只接收受控工具名称和审计编号，不展开工具参数。失败也会由上层 span 记录。
def traced_action(trace: Trace, parent: Span, tool: str, audit_id: str, action):
    with trace.span("tool", parent) as span:
        span.tags.update(tool=tool, audit=audit_id)
        return action()


# ACN-048 · 资源汇总
# 只要一段推理缺少统计，完整用量就是未知。错误次数按调用段统计，同一异常冒泡时可能影响多个段。
def usage(trace: Trace) -> dict:
    rows = [s.tags for s in trace.spans if s.name == "model"]
    counts = [r.get(k) for r in rows for k in ("input", "output")]
    return {"requests": len(rows), "tokens": None if None in counts else sum(counts),
            "failed_spans": sum(s.status not in {"ok", "running"} for s in trace.spans)}


# ACN-049 · 受控导出
# 导出已结束的段并限制扩展字段。白名单约束键名，值仍须由受信应用填入，不能将私密内容拼进名称。
def export(trace: Trace) -> str:
    allowed = {"prompt", "sources", "model", "input", "output", "server_ms", "client_ms", "tool", "audit"}
    records = []
    for span in trace.spans:
        if span.elapsed_ms is not None:
            data = asdict(span)
            data["tags"] = {k: v for k, v in data["tags"].items() if k in allowed}
            # tags 是公开字典。单独校验可导出的结束原因，避免转发任意文本或补写缺失证据。
            if span.name == "model" and (reason := _recorded_reason(span)) is not None:
                data["tags"]["done_reason"] = reason.value
            records.append(json.dumps(data, ensure_ascii=False))
    return "\n".join(records)


def _recorded_reason(span: Span) -> DoneReason | None:
    """只有明确记录 unknown 才能断言采集过原因。无标签和损坏的标签都缺乏可用证据。"""
    raw = span.tags.get("done_reason")
    if type(raw) is not str:
        return None
    try:
        return DoneReason(raw)
    except ValueError:
        return None


@dataclass(frozen=True)
class GenerationCounts:
    """四类结束证据互斥。ok 与 length 的交集单列，避免根据两个边际总数猜测。"""

    stopped: int
    length: int
    unknown: int
    unrecorded: int
    span_ok: int
    length_on_ok: int

    @property
    def attempts(self) -> int:
        return self.stopped + self.length + self.unknown + self.unrecorded


def generation_counts(trace: Trace) -> GenerationCounts:
    """按 model 段统计。调用方需在任务终结后提供完整轨迹，统计期间不得继续写入。"""
    if not trace.id.strip():
        raise ValueError("缺少执行轨迹编号")
    seen = set()
    counts = {DoneReason.STOP: 0, DoneReason.LENGTH: 0, DoneReason.UNKNOWN: 0, None: 0}
    ok = length_on_ok = 0
    for span in trace.spans:
        # 即使模型段都已关闭，父段仍可能在追加新调用。先核对整份轨迹，再选择统计对象。
        if span.trace != trace.id or not span.id.strip() or span.id in seen:
            raise ValueError("段归属错误或编号缺失、重复")
        seen.add(span.id)
        if span.elapsed_ms is None or span.status == "running":
            raise ValueError("轨迹仍有未结束的段")
        if span.name != "model":
            continue
        reason = _recorded_reason(span)
        counts[reason] += 1
        if span.status == "ok":
            ok += 1
            if reason is DoneReason.LENGTH:
                length_on_ok += 1

    return GenerationCounts(
        stopped=counts[DoneReason.STOP], length=counts[DoneReason.LENGTH],
        unknown=counts[DoneReason.UNKNOWN], unrecorded=counts[None],
        span_ok=ok, length_on_ok=length_on_ok,
    )
