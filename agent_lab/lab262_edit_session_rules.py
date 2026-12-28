"""LAB-262 “恢复默认”和“取消会话设置”会产生相同的规则吗？

本次用户明确修改当前会话偏好。rules 是 261 的合法快照，formats 给出字段和可选值。
仅修改 context.owner、context.session 对应且 turn 为 None 的会话层。按 edits 顺序
执行，每个字段最多一次。set 要求 value 在该字段可选值中，写入指定值。reset 写入
value 为 None 的规则，显式使用默认值。inherit 删除覆盖，允许下层偏好重新生效。
后两者要求 value 为 None。未知字段、未知动作、重复字段或非法值均抛 ValueError。
已有规则在原位置替换或删除。没有旧规则时，inherit 无操作，其余按编辑顺序追加。
返回完整规则元组，不得修改输入。空编辑与重复提交同一批编辑都应保持结果不变。

提示：类比 Java 后端的局部更新接口，省略字段、写入空值、删除记录是三种操作。
复盘：当前轮次另有临时格式时，为什么会话改动要等下一轮才看得出来？
"""

from .memory_forget import LIN, Owner
from .preferences import CONTEXTS, FORMATS, RULES, Context, Edit, Rule

HOOK = "edit_session_rules"


def solve(context: Context, rules: tuple[Rule, ...], formats: dict[str, tuple[str, ...]],
          edits: tuple[Edit, ...]) -> tuple[Rule, ...]:
    raise NotImplementedError("TODO LAB-262")


def check():
    ctx = CONTEXTS["pref-once"]
    other = (Rule(Owner("lab", "lin"), "style", "列表", "db"), Rule(LIN, "style", "表格", "web"))
    original = RULES + other
    reset = Edit("style", "reset")
    remove = Edit("style", "inherit")
    lang = Edit("language", "set", "中文")
    expected = (*original[:2], Rule(LIN, "style", None, "db"), *original[3:], Rule(LIN, "language", "中文", "db"))
    assert solve(ctx, original, FORMATS, ()) == original
    assert solve(ctx, original, FORMATS, (reset, lang)) == expected
    assert solve(ctx, expected, FORMATS, (reset, lang)) == expected
    assert solve(ctx, original, FORMATS, (remove,)) == original[:2] + original[3:]
    assert solve(ctx, (), FORMATS, (remove,)) == ()
    assert solve(ctx, (), FORMATS, (lang, reset)) == (expected[-1], expected[2])
    for bad in (reset, remove, Edit("language", "reset", "中文"), Edit("language", "inherit", "英文"),
                Edit("language", "set", "列表"), Edit("language", "set"), Edit("unknown", "reset"),
                Edit("language", "delete")):
        try:
            solve(ctx, original, FORMATS.copy(), (reset, bad))
        except ValueError:
            continue
        raise AssertionError(f"非法编辑必须整批拒绝 {bad!r}")
