"""第 24 周 · 个人智能体综合项目。"""

# ACN-162 · 个人任务边界
# 输入是一个已经认证的用户、一份问题与授权文档版本。用户身份、窗口和模型端点由调用应用配置，不能从自然语言任务中推导权限。
from dataclasses import dataclass
import json

from .agents.decision import Answer, Call, Observation, parse_action
from .agents.loop import Limits, Run, run
from .context import Budget, Fragment, Meter, build
from .llm.client import LLMClient
from .memory.hybrid import Chunk, retrieve, split
from .prompts.versions import Prompt, render
from .security import Destination, Level, Material, Origin, derived, guard, release
from .telemetry import Trace, context_tags, model_tags, usage
from .tools.registry import Registry, Tool


@dataclass(frozen=True)
class Research:
    owner: str
    question: str
    allowed: frozenset[tuple[str, int]]
    budget: Budget

    def __post_init__(self):
        if not self.owner.strip() or not self.question.strip():
            raise ValueError("问题或用户缺失")
