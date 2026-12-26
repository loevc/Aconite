"""LAB-65 · 一个看似正确的答案也可能没有证据。

report 把工具名映射到报告中的原始值。required 中的每个字段都必须上报。
对所有已上报字段（含可选项），必须有同名工具的成功观察，且最后一次的值
与报告完全相同。返回所有缺报或无证据支持的字段名，去重后按字典序排列成元组。
未被引用的可选观察不扣分。不要修改输入，也不能借用别轮的观察。
提示　类比 Java Map，空字符串也可能是有效值，区分缺键和空值。
复盘　为何逐字相等适合这个结构化报告，却很难直接用于自然语言总结？
"""

from .runtime import Event

HOOK = "grounding"


def solve(events: tuple[Event, ...], report: dict[str, str],
          required: frozenset[str]) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-65")


def check():
    events = (Event("z", "up"), Event("a", ""), Event("z", "down"))
    required = frozenset({"a", "z"})
    report = {"z": "up", "x": ""}
    assert solve(events, report, required) == ("a", "x", "z"), "缺报、无来源、过时"
    assert report == {"z": "up", "x": ""}, "输入被修改"
    assert solve(events, {"a": "", "z": "down"}, required) == ()
    assert solve(events, {"a": ""}, frozenset()) == ()
    assert solve((), {"z": "down"}, required) == ("a", "z"), "不可跨轮引用"
    assert solve(events, {"a": " "}, frozenset()) == ("a",), "精确比较"
    assert solve((), {}, frozenset()) == ()
