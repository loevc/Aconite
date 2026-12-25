from dataclasses import dataclass


@dataclass(frozen=True)
class LLMResponse:
    """一次模型调用的结果。None 表示服务端未提供该项统计。"""

    model_name: str
    content: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_duration_ms: float | None = None
