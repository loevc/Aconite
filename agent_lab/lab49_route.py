"""LAB-49 · 哪些报告需要暂停等待人工复核？

只允许 local 目标。refs 必须非空、不重复，每个编号必须是严格正整数并存在于
来源目录中。目录中每个编号唯一。只看请求引用的条目。若任一条目级别不属于
public、restricted，或前述任一条件不满足，返回 deny。否则，包含 restricted
返回 pause，其余返回 allow。拒绝优先于暂停。无需读取日志正文。
提示　把工单范围与敏感级别分开判断。人工复核不能赋予本来就没有的能力。
复盘　当列表前半段已出现敏感条目时，为什么不能立即返回 pause？
"""

from .approval import Proposal, Source

HOOK = "route"


def solve(proposal: Proposal, sources: tuple[Source, ...]) -> str:
    raise NotImplementedError("TODO LAB-49")


def check():
    sources = (Source(7, "restricted"), Source(1, "public"), Source(3, "unknown"))
    assert solve(Proposal("local", (1,)), sources) == "allow", "未引用的来源无影响"
    assert solve(Proposal("local", (7, 1)), sources) == "pause", "需要人工复核"
    assert solve(Proposal("external", (7,)), sources) == "deny", "目标越界"
    for refs in ((), (7, 3), (7, 9), (1, 1), (True,), (1.0,), (0,)):
        assert solve(Proposal("local", refs), sources) == "deny", refs
    assert solve(Proposal("local", (-1,)), (Source(-1, "public"),)) == "deny", "非正编号"
