"""从已确认的偏好生成本轮格式配置，不修改长期记忆。"""

from dataclasses import dataclass

from .memory_forget import LIN, Owner
from .runtime import Policies


@dataclass(frozen=True)
class Context:
    owner: Owner
    session: str
    turn: int


@dataclass(frozen=True)
class Rule:
    owner: Owner
    slot: str
    value: str | None
    session: str | None = None
    turn: int | None = None


@dataclass(frozen=True)
class Choice:
    value: str
    origin: str


DEFAULTS = {"language": "中文", "style": "段落"}
RULES = (
    Rule(LIN, "style", "短段落", "db", 3),
    Rule(LIN, "language", None, "db", 3),
    Rule(LIN, "style", "列表", "db"),
    Rule(LIN, "style", "表格"),
    Rule(LIN, "language", "英文"),
)
CONTEXTS = {
    "pref-once": Context(LIN, "db", 3),
    "pref-next": Context(LIN, "db", 4),
    "pref-elsewhere": Context(LIN, "web", 3),
    "pref-neighbor": Context(Owner("lab", "lin"), "db", 3),
}
CASES = {key: (261,) for key in CONTEXTS}
CASES["pref-demo"] = ()


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "pref-demo":
        return ("长期偏好：英文、表格。", "db 会话：改用列表。",
                "db 第 3 轮：仅本轮用短段落，语言回到默认中文。", "预测第 4 轮和 web 会话的回答格式。")
    if policy.resolve_preferences is None:
        raise ValueError("需要 LAB-261")
    context = CONTEXTS[case]
    choices = policy.resolve_preferences(context, DEFAULTS.copy(), RULES)
    if not isinstance(choices, dict) or set(choices) != set(DEFAULTS):
        raise ValueError("回答选项缺失或越界")
    for slot, choice in choices.items():
        if not isinstance(choice, Choice) or choice.origin not in ("turn", "session", "memory", "default"):
            raise ValueError("未知偏好来源")
        permitted = {r.value for r in RULES if r.owner == context.owner and r.slot == slot
                     and r.value is not None and r.session in (None, context.session)
                     and r.turn in (None, context.turn)}
        if choice.value != DEFAULTS[slot] and choice.value not in permitted:
            raise ValueError("不可使用范围外的偏好")
    return tuple(f"{slot}={choices[slot].value} ({choices[slot].origin})" for slot in DEFAULTS)
