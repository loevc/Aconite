"""第 7 周 · 执行可观测性。"""

# ACN-043 · 追踪标识
# 一次任务共享 trace，每段工作单独拥有 span。父编号表示调用关系，不能用时间先后推断因果。
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from time import perf_counter_ns
from uuid import uuid4
import json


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
    span.tags.update(model=response.model_name, input=response.input_tokens,
                     output=response.output_tokens, server_ms=response.total_duration_ms,
                     client_ms=response.round_trip_ms)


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
            records.append(json.dumps(data, ensure_ascii=False))
    return "\n".join(records)
