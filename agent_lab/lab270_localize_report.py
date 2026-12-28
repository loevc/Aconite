"""LAB-270 用户要求英文短答，但必要限制说明没有英文译文，怎么办？

parts 按报告顺序排列，key 唯一，至少一项 required。None 表示缺译。
先尝试用户指定语言，只有所有必选项都有该语言译文时才可用，否则整篇换另一种语言。
两种语言都无法覆盖必选项时抛 ValueError。短段落只选必选项，段落、列表、表格还要
选取最终语言有译文的所有可选项。保留原顺序，返回 Selection，由运行时附上原始引用。
语言和格式取值见 preferences.FORMATS，未知选项抛 ValueError。

提示：类似 Java 服务生成多语言通知，先确定整份文档的语言，再决定显示哪些行。
复盘：如果按行逐个回退，用户会看到什么？哪些信息不应因“简短”而消失？
"""

from .localized_report import INCOMPLETE, REPORT, Part, Selection

HOOK = "localize_report"


def solve(parts: tuple[Part, ...], language: str, style: str) -> Selection:
    raise NotImplementedError("TODO LAB-270")


def check():
    assert solve(REPORT, "英文", "短段落") == Selection("英文", ("finding", "limit"))
    assert solve(INCOMPLETE, "英文", "表格") == Selection("中文", ("finding", "detail", "limit"))
    extra = Part("extra", False, "补充", None)
    main = Part("main", True, None, "Possible outage", (8,))
    assert solve((extra, main), "中文", "段落") == Selection("英文", ("main",))
    assert solve((extra, *REPORT), "英文", "列表") == Selection("英文", ("finding", "detail", "limit"))
    assert solve((extra, *REPORT), "中文", "段落") == Selection("中文", ("extra", "finding", "detail", "limit"))
    for args in (((main, INCOMPLETE[-1]), "中文", "短段落"), (REPORT, "未知", "列表"), (REPORT, "英文", "未知")):
        try:
            solve(*args)
        except ValueError:
            continue
        raise AssertionError("不能生成完整单语报告时应拒绝")
