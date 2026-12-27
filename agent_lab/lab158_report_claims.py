"""LAB-158 · 恢复完成后选择能写进报告的结论。

disk 是独立工具的读数或 None。仅精确为 100% 时加入 disk-full。
text 是模型希望引用的原文，未核准时也可能有内容。仅当原文精确为
no space 且 channel 为 live、archive 或 mixed 时加入 space-alert。
若两项事实都成立，最后追加 suspect，表示待复核的假设。其余情况都
追加 unknown。按上述次序返回条目编号元组，不输出工具原文。
这是本练习的保守报告规则。缺少可引用的告警并不能证明没有告警。
提示　类比 Java 的白名单模板，先分开判断事实，再评估组合条件。
复盘　如果两个渠道都有同一条日志，为什么仍不能断言磁盘已满是根因？
"""

HOOK = "report_claims"


def solve(disk: str | None, text: str, channel: str | None) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-158")


def check():
    for channel in ("live", "archive", "mixed"):
        assert solve("100%", "no space", channel) == ("disk-full", "space-alert", "suspect")
    for channel in (None, "both", "unknown", ""):
        assert solve("100%", "no space", channel) == ("disk-full", "unknown")
    assert solve("99%", "no space", "archive") == ("space-alert", "unknown")
    assert solve(None, "no space", "live") == ("space-alert", "unknown")
    assert solve("100%", "no space?", "mixed") == ("disk-full", "unknown")
    assert solve(None, "no space", None) == ("unknown",)
    assert solve("100% ", "no error", "live") == ("unknown",)
