"""第 20 周 · 经验与策略改进。"""

# ACN-134 · 失败样本
# 从可观察轨迹提取任务类型、策略版本和结果。保留受控引用而非完整对话，避免二次传播私密数据。
from dataclasses import dataclass
from collections import defaultdict

from .skills import Skill
from .evaluation import Outcome, compare


@dataclass(frozen=True)
class Episode:
    trace: str
    family: str
    policy: str
    actions: tuple[str, ...]
    resolved: bool
    failure: str | None = None

    task_id: str = ""

    def __post_init__(self):
        if not self.trace or self.resolved == bool(self.failure):
            raise ValueError("成功与失败描述不一致")
