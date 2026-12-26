"""Agent 持有本次请求的消息快照。计量由受信应用提供，模型客户端只负责推理。"""

from dataclasses import dataclass, field

from ..context import Meter


@dataclass(frozen=True)
class MessageSnapshot:
    """只支持当前 role/content 文本协议。隐藏默认展示中的正文，仍须按原材料保护。"""

    rows: tuple[tuple[str, str], ...] = field(repr=False)

    def __post_init__(self):
        # frozen 仅限制字段赋值，必须同时排除元组中夹带可变容器的情况。
        if type(self.rows) is not tuple or not self.rows:
            raise ValueError("需要非空消息快照")
        for row in self.rows:
            if (type(row) is not tuple or len(row) != 2 or type(row[0]) is not str
                    or not row[0].strip() or type(row[1]) is not str):
                raise ValueError("消息角色或正文无效")

    @classmethod
    def capture(cls, messages: list[dict[str, str]]) -> "MessageSnapshot":
        rows = []
        for message in messages:
            # 若协议新增字段，先同步计量和发送逻辑，不能静默丢弃未计量的部分。
            if not isinstance(message, dict) or message.keys() != {"role", "content"}:
                raise ValueError("报价仅支持角色和正文两项字段")
            rows.append((message["role"], message["content"]))
        return cls(tuple(rows))

    def messages(self) -> list[dict[str, str]]:
        return [{"role": role, "content": content} for role, content in self.rows]

    def count(self, meter: Meter) -> int:
        # 每个候选独享一个副本。即使计量器保留了它，之后也改不到快照和其他候选。
        messages = self.messages()
        count = meter(messages)
        if self.capture(messages) != self:
            raise ValueError("计量期间消息发生变化")
        if type(count) is not int or count < 0:
            raise ValueError("输入计数必须为非负整数")
        return count
