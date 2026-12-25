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


# ACN-039 · 版本仓库
# 同名版本只追加。新建候选不改变正在使用的版本，内存仓库仅适用于单进程教学。
class Releases:
    def __init__(self):
        self.history: dict[str, list[Prompt]] = {}
        self.active: dict[str, int] = {}

    def add(self, prompt: Prompt) -> None:
        variables(prompt)
        rows = self.history.setdefault(prompt.name, [])
        if prompt.revision != len(rows) + 1:
            raise ValueError("需要连续版本")
        rows.append(prompt)

    def get(self, name: str, revision: int) -> Prompt:
        if revision < 1 or revision > len(self.history.get(name, [])):
            raise LookupError("未登记的版本")
        return self.history[name][revision - 1]


# ACN-040 · 变更审阅
# 逐行对比指令并展示版本号。新增变量会影响旧配置，即便文字差别很小也需重新核对绑定。
def changes(old: Prompt, new: Prompt) -> str:
    if old.name != new.name:
        raise ValueError("请选择相同任务的模板")
    return "\n".join(unified_diff(old.instructions.splitlines(), new.instructions.splitlines(),
                                  str(old.revision), str(new.revision), lineterm=""))


# ACN-041 · 发布与回退
# 回退只移动指针，历史继续保留。先用目标配置渲染，再比较预期旧版本，防止基于过期信息发布。
def activate(repo: Releases, name: str, target: int, expected: int | None, settings: dict) -> None:
    render(repo.get(name, target), settings)
    if repo.active.get(name) != expected:
        raise RuntimeError("活动版本已变化")
    # 多进程部署需将比较与更新放在同一个存储事务。
    repo.active[name] = target


# ACN-042 · 固定请求版本
# 任务启动时解析一次活动指针。后续步骤复用返回的版本与文本，避免执行中途发生提示漂移。
def request(repo: Releases, name: str, settings: dict, payload: dict):
    p = repo.get(name, repo.active[name])
    return p.revision, [
        {"role": "system", "content": render(p, settings)},
        {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
    ]
