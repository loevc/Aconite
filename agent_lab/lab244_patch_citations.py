"""LAB-244 限制模型修订的范围。

keys 是可信且唯一的消息编号，issues 是 243 对 draft 的准确反馈。每个非空编号的
问题都需要 patch 中恰好一条同编号替代项。禁止新增其他编号（包括已通过的编号）、
漏项、非字符串编号或重复项。任一违规整批返回 None。foreign 不要求模型补写，
直接丢弃原草稿中的所有陌生编号。替换时删除该编号的全部旧副本，保留未被点名的
合法条目，按 keys 顺序返回 Citation 元组。此处仅合并，内容对错交给下轮复核。
输入只读。草稿可能含非字符串编号。

提示：类似 Java 的批量局部更新接口，服务端掌握可写字段集合。
复盘：如果 patch 重发了一份完全相同的合格条目，为什么本协议仍拒绝它？
"""

from .citation_repair import EXTRA, GOOD, GUESS, HIDDEN, Issue, STATUS_CITE, WRONG
from .tool_receipts import Citation

HOOK = "patch_citations"


def solve(keys: tuple[str, ...], draft: tuple[Citation, ...], issues: tuple[Issue, ...],
          patch: tuple[Citation, ...]) -> tuple[Citation, ...] | None:
    raise NotImplementedError("TODO LAB-244")


def check():
    keys = ("r2", "r1")
    issues = (Issue("r2", "state"),)
    assert solve(keys, GUESS, issues, (HIDDEN,)) == GOOD
    for patch in ((), GOOD, (EXTRA,), (HIDDEN, HIDDEN), (Citation([], "ok"),)):
        assert solve(keys, GUESS, issues, patch) is None
    both = (Issue("r2", "missing"), Issue("r1", "duplicate"))
    assert solve(keys, (WRONG, STATUS_CITE), both, GOOD[::-1]) == GOOD
    assert solve(keys, (WRONG, STATUS_CITE), both, (HIDDEN,)) is None
    dirty = GOOD[::-1] + (EXTRA, Citation([], "ok"))
    assert solve(keys, dirty, (Issue(None, "foreign"),), ()) == GOOD
    assert solve(keys, (HIDDEN, WRONG), (Issue("r1", "content"),), (WRONG,)) == (HIDDEN, WRONG)
    assert solve((), (), (), ()) == ()
