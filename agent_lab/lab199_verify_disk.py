"""LAB-199 模型引用的磁盘读数属于当前回合吗？

draft 为已解码的字典，必须恰好包含 call、tool、percent。前两项为非空白字符串，
后者严格为 0..100 的整数，拒绝布尔和浮点数。工具读数字段已由运行时校验。
在指定 ticket、turn 范围内按 call 查找，调用号跨回合可复用。
完全相同的重复读数可合并。同号有不同记录即冲突，即使草稿恰好匹配其中之一也要拒绝。
仅当唯一读数的工具和值都与草稿精确相同时返回该 Evidence。其他情况返回 None。
输入只读，不拼接模型文本。

提示：类比 Java 的复合主键，先划定记录范围，再核对模型声明。
复盘：为什么把 percent 放进查询条件会漏掉相互矛盾的回执？
"""

from dataclasses import replace

from .capstone import DRAFT, Evidence, PRIOR, READING, TICKET, TURN

HOOK = "verify_disk"


def solve(ticket: str, turn: int, evidence: tuple[Evidence, ...], draft: dict) -> Evidence | None:
    raise NotImplementedError("TODO LAB-199")


def check():
    other = replace(READING, ticket="DB-8", percent=12)
    rows = (other, PRIOR, READING, READING)
    assert solve(TICKET, TURN, rows, DRAFT) == READING
    assert solve(TICKET, TURN, (other, PRIOR), DRAFT) is None
    assert solve(TICKET, TURN, rows + (replace(READING, tool="mirror"),), DRAFT) is None
    assert solve(TICKET, TURN, rows + (replace(READING, percent=0),), DRAFT) is None
    for draft in ({}, dict(DRAFT, note="ok"), dict(DRAFT, percent=42.0),
                  dict(DRAFT, tool="mirror"), dict(DRAFT, call=[]), dict(DRAFT, percent=100)):
        assert solve(TICKET, TURN, rows, draft) is None
    for value in (0, 1, 100):
        item = Evidence("x", 9, "z", "mirror", value)
        draft = {"call": "z", "tool": "mirror", "percent": value}
        assert solve("x", 9, (item,), draft) == item
        assert solve("x", 9, (item,), dict(draft, percent=bool(value))) is None
