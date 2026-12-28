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


@dataclass(frozen=True)
class Edit:
    slot: str
    action: str
    value: str | None = None


FORMATS = {"language": ("中文", "英文"), "style": ("段落", "短段落", "表格", "列表")}
EDITS = {
    "pref-reset": ("pref-next", (Edit("style", "reset"),)),
    "pref-inherit": ("pref-next", (Edit("style", "inherit"),)),
    "pref-shadow": ("pref-once", (Edit("style", "inherit"),)),
    "pref-batch": ("pref-next", (Edit("language", "set", "中文"), Edit("style", "reset"))),
    "pref-invalid": ("pref-next", (Edit("language", "reset"), Edit("style", "set", "未知"))),
}
CASES.update({name: (261, 262) for name in EDITS})
CASES["pref-edit-demo"] = ()


def update(policy, context, edits):
    if policy.edit_session_rules is None:
        raise ValueError("需要 LAB-262")
    rules = policy.edit_session_rules(context, RULES, FORMATS.copy(), edits)
    slots = {edit.slot for edit in edits}

    def targeted(rule):
        return (rule.owner == context.owner and rule.session == context.session
                and rule.turn is None and rule.slot in slots)

    if not isinstance(rules, tuple) or not all(isinstance(r, Rule) for r in rules):
        raise ValueError("规则格式错误")
    if tuple(r for r in rules if not targeted(r)) != tuple(r for r in RULES if not targeted(r)):
        raise ValueError("不可修改目标之外的偏好")
    changed = [r for r in rules if targeted(r)]
    if len(changed) != len({r.slot for r in changed}) or any(
        r.slot not in FORMATS or (r.value is not None and r.value not in FORMATS[r.slot]) for r in changed
    ):
        raise ValueError("会话偏好重复或取值无效")
    return rules


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "pref-edit-demo":
        return ("长期偏好为表格，会话当前用列表，默认格式为段落。",
                "甲：这个会话用默认格式。", "乙：取消这个会话的格式设置。", "预测甲、乙分别会看到什么格式。")
    if case == "pref-demo":
        return ("长期偏好：英文、表格。", "db 会话：改用列表。",
                "db 第 3 轮：仅本轮用短段落，语言回到默认中文。", "预测第 4 轮和 web 会话的回答格式。")
    if policy.resolve_preferences is None:
        raise ValueError("需要 LAB-261")
    name, edits = EDITS.get(case, (case, ()))
    context = CONTEXTS[name]
    rules = update(policy, context, edits) if edits else RULES
    choices = policy.resolve_preferences(context, DEFAULTS.copy(), rules)
    if not isinstance(choices, dict) or set(choices) != set(DEFAULTS):
        raise ValueError("回答选项缺失或越界")
    for slot, choice in choices.items():
        if not isinstance(choice, Choice) or choice.origin not in ("turn", "session", "memory", "default"):
            raise ValueError("未知偏好来源")
        permitted = {r.value for r in rules if r.owner == context.owner and r.slot == slot
                     and r.value is not None and r.session in (None, context.session)
                     and r.turn in (None, context.turn)}
        if choice.value != DEFAULTS[slot] and choice.value not in permitted:
            raise ValueError("不可使用范围外的偏好")
    return tuple(f"{slot}={choices[slot].value} ({choices[slot].origin})" for slot in DEFAULTS)
