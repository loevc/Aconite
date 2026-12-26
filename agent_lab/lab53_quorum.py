"""LAB-53 · 两人复核如何避免重复计票？

votes 已按接收顺序排列，actor 来自模拟认证入口。仅统计当前 ticket_id、
属于 reviewers、不是 requester 本人且 approve 是严格布尔值的票。
每名审核人只有第一张合法票有效，后续重复或改票均忽略。
对当前整个批次结算。任一有效拒绝返回 veto，否则不同审核人同意数达到 required
返回 approve，未达到返回 wait。required 为正整数，人数不足也只能等待。
提示　先区分无效票和合法票，再考虑每个身份的首次决定。达到阈值就能提前返回吗？
复盘　若要支持撤回，票据的顺序与批次截止时间应该由谁维护？
"""

from .approval import Vote

HOOK = "quorum"


def solve(ticket_id: str, requester: str, reviewers: frozenset[str],
          votes: tuple[Vote, ...], required: int) -> str:
    raise NotImplementedError("TODO LAB-53")


def check():
    def judge(*votes, required=2):
        return solve("t", "owner", frozenset({"owner", "a", "b", "c"}), votes, required)

    a, b = Vote("t", "a", True), Vote("t", "b", True)
    assert judge() == "wait", "尚无投票"
    assert judge(a, a, Vote("t", "owner", True), Vote("t", "guest", True)) == "wait", "独立身份"
    assert judge(a, Vote("other", "b", True), Vote("t", "c", 1)) == "wait", "范围与类型"
    assert judge(a, b, required=3) == "wait", "使用调用方阈值"
    assert judge(a, required=1) == "approve", "一个有效身份"
    assert judge(a, b, Vote("t", "c", False)) == "veto", "拒绝优先"
    assert judge(a, Vote("t", "a", False), b) == "approve", "不能改票"
    assert judge(Vote("t", "a", False), a, b) == "veto", "首次合法决定"
    assert judge(Vote("t", "a", 0), a, b, Vote("t", "guest", False)) == "approve", "无效票不占位"
