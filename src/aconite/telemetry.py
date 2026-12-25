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
