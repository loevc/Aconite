"""使用虚构的模型目录和固定样本演练路由。"""

from dataclasses import dataclass

from .runtime import Policies

CASES = {"model-short": (76,), "model-long": (76,)}


@dataclass(frozen=True)
class Model:
    name: str
    features: frozenset[str]
    context: int
    max_output: int


TOOLS = frozenset({"json", "tools"})
MODELS = (
    Model("plain", frozenset({"json"}), 512, 128),
    Model("swift", TOOLS, 100, 32),
    Model("steady", TOOLS, 256, 64),
)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if policy.eligible is None:
        raise ValueError("需要 LAB-76")
    tokens = 81 if case == "model-long" else 80
    names = policy.eligible(MODELS, TOOLS, tokens, 20)
    catalog = {m.name: m for m in MODELS}
    if not isinstance(names, tuple) or any(type(n) is not str or n not in catalog for n in names):
        raise ValueError("需要目录中的模型名称元组")
    if len(set(names)) != len(names):
        raise ValueError("重复模型")
    for name in names:
        model = catalog[name]
        if not TOOLS <= model.features or model.context < tokens + 20 or model.max_output < 20:
            raise ValueError("模型无法承载请求")
    return (f"input={tokens} reserve=20", "eligible=" + ",".join(names))
