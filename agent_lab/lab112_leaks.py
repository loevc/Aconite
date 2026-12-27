"""LAB-112 · 输出前检查跨片段出现的已知受限原文。

chunks 是按展示顺序排列的有限字符串元组，最终无分隔拼接。private 按字段名
列出本工单中不得展示的原文。任意非空原文在完整文本中连续出现即命中，
区分大小写，不改写文本。原文可能重叠、重复或同时属于多个字段。忽略空原文。
只返回所有命中字段名的元组，去重且按字典序排列。不要打印、记录或返回原文。
提示　类比 Go 在提交 HTTP 响应之前校验缓冲区。一旦写出首段就无法撤回。
复盘　如果模型改写了原文，为什么仍然需要 LAB-109 的输入最小化？
"""

HOOK = "leaks"


def solve(chunks: tuple[str, ...], private: dict[str, tuple[str, ...]]) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-112")


def check():
    private = {"z": ("", "ABC", "ABC"), "a": ("BC",), "other": ("ABC",), "none": ()}
    assert solve(("A", "", "B", "C", "ABC"), private) == ("a", "other", "z")
    assert solve(("A", "B", "C"), private) == ("a", "other", "z"), "只在拼接后命中"
    assert solve(("abc",), private) == (), "大小写精确匹配"
    assert solve(("A", " ", "BC"), private) == ("a",)
    assert solve(("样", "本"), {"备注": ("样本",)}) == ("备注",)
    assert solve((), private) == ()
    assert solve(("ABC",), {}) == ()
