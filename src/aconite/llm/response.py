from dataclasses import dataclass
from enum import Enum


class DoneReason(Enum):
    """仅描述生成为何停止。缺少证据时，不能从 Token 数量推断停止原因。"""

    UNKNOWN = "unknown"
    STOP = "stop"
    LENGTH = "length"


@dataclass(frozen=True)
class LLMResponse:
    """一次模型调用的结果。None 表示服务端未提供该项统计。"""

    model_name: str
    content: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_duration_ms: float | None = None
    generation_ms: float | None = None
    round_trip_ms: float | None = None
    done_reason: DoneReason = DoneReason.UNKNOWN

    @property
    def tokens_per_second(self) -> float | None:
        """ACN-001 仅度量 Decode，避免把网络等待与模型加载算入生成速度。"""
        if self.output_tokens is None or not self.generation_ms:
            return None
        return self.output_tokens * 1000 / self.generation_ms
