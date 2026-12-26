"""Agent 在消费正文之前检查生成证据。模型客户端仍可返回带计数的原始响应。"""

from ..llm.client import LLMError
from ..llm.response import DoneReason, LLMResponse


class GenerationTruncated(LLMError):
    """明确触及长度限制。只复制计数，避免异常消息携带模型正文。"""

    def __init__(self, reply: LLMResponse) -> None:
        super().__init__("生成触及长度限制，正文可能不完整")
        self.input_tokens = reply.input_tokens
        self.output_tokens = reply.output_tokens


def checked_content(reply: LLMResponse) -> str:
    """拦截已知截断。未报告原因时沿用原有内容校验，调用方仍须检查格式、证据和权限。"""
    if reply.done_reason is DoneReason.LENGTH:
        raise GenerationTruncated(reply)
    return reply.content
