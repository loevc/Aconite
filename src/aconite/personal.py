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


# ACN-163 · 资料装载
# 先按所有者、版本和目标数据等级过滤，再切分与召回。模型只接触短编号，应用保留原文的文档名、版本与字符偏移。
@dataclass(frozen=True)
class Passage:
    source: Material
    chunk: Chunk


def index(task: Research, library: dict[tuple[str, int], Material],
          endpoint: Destination, destinations: frozenset[str]) -> dict[str, Passage]:
    chunks = []
    for key in sorted(task.allowed):
        item = library.get(key)
        if not item or item.owner != task.owner or item.origin != Origin.DOCUMENT:
            continue
        if item.ref != key[0]:
            raise ValueError("文档编号不一致")
        # 先检查目标再触碰材料，避免日后替换编码器时越界。
        text = release(item, endpoint, destinations)
        chunks.extend(c for c in split(*key, text) if c.text.strip())
    found = retrieve(task.question, chunks, set(task.allowed), k=6)
    return {f"E{i}": Passage(library[c.ref[:2]], c) for i, c in enumerate(found, 1)}


# ACN-164 · 最小工具面
# 只读工具捕获当前任务的候选映射。调用者不能传入文件路径、SQL 或用户编号，猜测未分配的引用只会得到失败观察。
def reader(candidates: dict[str, Passage]) -> Registry:
    def read(ref: str) -> str:
        if ref not in candidates:
            raise LookupError("来源不在本任务中")
        return candidates[ref].chunk.text

    return Registry(Tool("read", "按当前证据编号读取完整片段", (("ref", str),), read))
