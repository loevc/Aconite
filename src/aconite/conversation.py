"""ACN-002 会话持有历史，模型只接收本次选中的消息。"""

from dataclasses import dataclass, field

from .agents.generation import checked_content
from .llm.client import LLMClient
from .llm.response import DoneReason, LLMResponse


@dataclass
class Conversation:
    client: LLMClient
    system: str = ""
    max_turns: int = 6
    history: list[tuple[str, LLMResponse]] = field(default_factory=list, init=False)

    def context(self, prompt: str) -> list[dict[str, str]]:
        """按完整问答裁剪，防止只留下脱离问题的回答。轮数无法保证 Token 不超限。"""
        if self.max_turns < 0 or not prompt.strip():
            raise ValueError("需要非空问题和非负历史轮数")
        messages = []
        if self.system:
            messages.append({"role": "system", "content": self.system})
        # Python 的 [-0:] 会取到全部元素，因此显式计算起点。
        start = max(0, len(self.history) - self.max_turns)
        for question, reply in self.history[start:]:
            # history 可由外部填入。旧响应的计数不属于本轮，发送前拒绝且不携带旧用量。
            if reply.done_reason is DoneReason.LENGTH:
                raise ValueError("选中的会话历史包含长度截断的回答")
            messages.append({"role": "user", "content": question})
            messages.append({"role": "assistant", "content": reply.content})
        messages.append({"role": "user", "content": prompt})
        return messages

    def ask(self, prompt: str) -> LLMResponse:
        # 仅成功后追加，失败请求不会污染下一轮。reply.input_tokens 已含历史。
        reply = self.client.complete(self.context(prompt))
        checked_content(reply)
        self.history.append((prompt, reply))
        return reply

    def clear(self) -> None:
        """仅清除此会话的问答，保留会话级系统指令。"""
        self.history.clear()
