"""把已核验的诊断内容交给受限的双语模板，原始引用由运行时保管。"""

from dataclasses import dataclass, replace

from .preferences import CONTEXTS, FORMATS, RULES, resolve


@dataclass(frozen=True)
class Part:
    key: str
    required: bool
    zh: str | None
    en: str | None
    refs: tuple[int, ...] = ()


@dataclass(frozen=True)
class Selection:
    language: str
    keys: tuple[str, ...]


REPORT = (
    Part("finding", True, "疑似磁盘已满", "The disk may be full", (3, 4, 2)),
    Part("detail", False, "磁盘使用率为 100%", "Disk usage is 100%", (2,)),
    Part("limit", True, "尚未确认停机原因", "The cause of the outage is unconfirmed"),
)
INCOMPLETE = (*REPORT[:-1], replace(REPORT[-1], en=None))
CASES = {
    "local-demo": (), "local-list": (270,), "local-fallback": (270,), "local-short": (270,),
    "local-turn": (261, 270), "local-next": (261, 270), "local-web": (261, 270),
}
CONTEXT = {"local-turn": "pref-once", "local-next": "pref-next", "local-web": "pref-elsewhere"}


def render(parts, selection, style):
    if not isinstance(selection, Selection) or selection.language not in FORMATS["language"]:
        raise ValueError("无效的报告语言")
    keys = selection.keys
    if not isinstance(keys, tuple) or keys != tuple(p.key for p in parts if p.key in keys):
        raise ValueError("内容编号越界、重复或乱序")
    if any(p.required and p.key not in keys for p in parts):
        raise ValueError("不得丢弃必要内容")
    chinese = selection.language == "中文"
    lines = []
    for part in parts:
        if part.key not in keys:
            continue
        phrase = part.zh if chinese else part.en
        if not phrase:
            raise ValueError("所选语言缺少译文")
        if part.refs:
            phrase += " [" + ",".join(map(str, part.refs)) + "]"
        lines.append(phrase)
    if style == "列表":
        return tuple("- " + line for line in lines)
    if style == "表格":
        header = "| 诊断 |" if chinese else "| Diagnosis |"
        return (header, "| --- |", *(f"| {line} |" for line in lines))
    stop = "。" if chinese else ". "
    return ((stop.join(lines) + stop).rstrip(),)


def play(policy, case):
    if case == "local-demo":
        return ("用户要求英文短段落。结论有英文译文，必要的限制说明只有中文。",
                "怎样保持全文语言一致，同时保留疑似判断、原始引用和限制说明？")
    if policy.localize_report is None:
        raise ValueError("需要 LAB-270")
    language, style = "英文", "短段落" if case == "local-short" else "列表"
    if case in CONTEXT:
        choices = resolve(policy, CONTEXTS[CONTEXT[case]], RULES)
        language, style = choices["language"].value, choices["style"].value
    parts = INCOMPLETE if case == "local-fallback" else REPORT
    selection = policy.localize_report(parts, language, style)
    return render(parts, selection, style)
