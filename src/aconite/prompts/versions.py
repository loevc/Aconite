"""第 6 周 · 提示词工程。"""

# ACN-036 · 模板快照
# 为每份指令保存名称、递增版本与变更理由。冻结快照避免回看旧轨迹时意外读到新指令，修改需创建新版本。
from dataclasses import dataclass
from string import Template
from difflib import unified_diff
import json


@dataclass(frozen=True)
class Prompt:
    name: str
    revision: int
    instructions: str
    change: str

    def __post_init__(self):
        if self.revision < 1 or not all(s.strip() for s in (self.name, self.instructions, self.change)):
            raise ValueError("版本或说明无效")


# ACN-037 · 模板变量
# 从美元占位符提取变量，用双美元符号表达字面量。占位符解析发生在渲染前，避免缺失配置到在线调用才暴露。
def variables(prompt: Prompt) -> set[str]:
    template = Template(prompt.instructions)
    if not template.is_valid():
        raise ValueError("模板占位符语法无效")
    return set(template.get_identifiers())


# ACN-038 · 严格绑定
# 只绑定受信配置并一次替换。遗漏变量或拼写错误会改变约束，不允许用空字符串静默代替。
def render(prompt: Prompt, settings: dict[str, str]) -> str:
    if settings.keys() != variables(prompt) or not all(v.strip() for v in settings.values()):
        raise ValueError("模板配置不匹配")
    return Template(prompt.instructions).substitute(settings)
