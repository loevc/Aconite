"""LAB-261 用户说“仅这次”，如何避免下一轮继续沿用？

defaults 给出可配置字段及默认值。rules 是已核验快照，每个作用域每字段最多一条，
顺序任意。仅考虑 owner 完全相同的规则，忽略默认表以外的字段。逐字段决定 Choice：
当前会话且当前轮次的 turn 优先，其次是当前会话且 turn 为空的 session，
再其次是 session 和 turn 都为空的 memory，最后是 default。轮次仅在会话内有意义。
命中规则但 value 为 None 表示明确使用默认值，origin 仍填命中层，不能继续向下查找。
返回覆盖全部默认字段的字典。只读输入，不写回记忆，也不依赖上次调用的结果。

提示：类比 Java 配置覆盖，Map.get 读到 null 时还要区分“没有配置”和“明确重置”。
复盘：若把本轮合并结果直接存成长久偏好，下一轮哪些信息会丢失？
"""

from .memory_forget import LIN, Owner
from .preferences import Choice, Context, DEFAULTS, RULES, Rule

HOOK = "resolve_preferences"


def solve(context: Context, defaults: dict[str, str], rules: tuple[Rule, ...]) -> dict[str, Choice]:
    raise NotImplementedError("TODO LAB-261")


def check():
    defaults = DEFAULTS.copy()
    now = Context(LIN, "db", 3)
    expected = {"language": Choice("中文", "turn"), "style": Choice("短段落", "turn")}
    assert solve(now, defaults, RULES) == expected
    assert solve(now, defaults, RULES[::-1]) == expected
    assert solve(Context(LIN, "db", 4), defaults, RULES) == {
        "language": Choice("英文", "memory"), "style": Choice("列表", "session")}
    assert solve(Context(LIN, "web", 3), defaults, RULES) == {
        "language": Choice("英文", "memory"), "style": Choice("表格", "memory")}
    for owner in (Owner("lab", "lin"), Owner("ops", "yan")):
        assert solve(Context(owner, "db", 3), defaults, RULES) == {
            "language": Choice("中文", "default"), "style": Choice("段落", "default")}
    extra = (Rule(LIN, "tone", "formal"), Rule(LIN, "tone", None, "db"), Rule(LIN, "other", "ignored"))
    assert solve(now, {"tone": "normal"}, extra) == {"tone": Choice("normal", "session")}
    assert solve(now, {}, RULES) == {}
    assert defaults == DEFAULTS
