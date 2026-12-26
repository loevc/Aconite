"""LAB-10 · 检查模型引用是否能回到本轮取到的原文。

给定本轮检索结果和模型提出的引用，全部有效时才返回 True。空引用列表拒绝。
每条引用必须指定本轮存在的 ID，摘录不可为空或全空白，必须是对应原文的连续子串，
区分大小写，禁止改写。完全相同的引用不可重复。同一笔记可以有多条不同摘录。
提示　类似用外键定位记录再对字段做一致性检查，单独验证两列会有什么漏洞？
复盘　即使摘录精准，能否证明模型对故障原因的推断成立？
"""

from .memory import Citation, Note

HOOK = "cite"


def solve(notes: tuple[Note, ...], claims: tuple[Citation, ...]) -> bool:
    raise NotImplementedError("TODO LAB-10")


def check():
    notes = (Note("x", "u", "s", "disk quota"), Note("y", "u", "s", "logs busy"))
    disk = Citation("x", "disk")
    logs = Citation("y", "logs busy")
    assert solve(notes, (disk, logs)) is True, "多来源"
    assert solve(notes, (disk, Citation("x", "quota"))) is True, "同源多段"
    assert solve((), (disk,)) is False, "空候选"
    assert solve(notes, ()) is False, "无来源"
    for invalid in (disk, Citation("z", "disk"), Citation("x", "logs busy"),
                    Citation("y", "Logs"), Citation("y", "logsbusy"),
                    Citation("x", ""), Citation("y", " ")):
        assert solve(notes, (disk, invalid)) is False, invalid
