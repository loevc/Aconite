"""LAB-83 · 从下游分页回执中恢复占位请求的结果，不能把第一页当成全部证据。

key 是 (task, request, tool)。pages 是同一快照的若干页，可能空页、重复、乱序。
忽略其他任务或请求。同一任务和请求出现不同工具，或出现不同终态，返回
("conflict", None)，即使没读完也如此。终态为 done（附字符串，可为空）或
failed（无值）。不同的 done 值也构成冲突。重复同一终态不冲突，pending
不覆盖终态。没有冲突时，若 complete 为假或没有终态，返回 ("unknown", None)。
否则返回唯一终态的 (status, value)。输入回执均合法。任何结果都不授权重发。
提示　类比 Go 消费分页查询，区分已发现矛盾与尚未取得完整证据。
复盘　如果下游每一页都在不同时间读取，读到最后一页就能排除漏读吗？
"""

from .reservation import Receipt

HOOK = "recover"


def solve(key: tuple[str, str, str], pages: tuple[tuple[Receipt, ...], ...],
          complete: bool) -> tuple[str, str | None]:
    raise NotImplementedError("TODO LAB-83")


def check():
    key = ("t", "r", "disk")
    done = Receipt(*key, "done", "")
    failed = Receipt(*key, "failed")
    waiting = Receipt(*key, "pending")
    foreign = (Receipt("x", "r", "disk", "failed"), Receipt("t", "s", "disk", "failed"))
    pages = (foreign, (done,), (), (waiting, done))
    assert solve(key, pages, True) == ("done", ""), "空值和跨页重复"
    assert solve(key, pages, False) == ("unknown", None), "末页尚未到达"
    assert solve(key, ((failed, waiting, failed),), True) == ("failed", None)
    assert solve(key, (foreign, (waiting,)), True) == ("unknown", None)
    assert solve(key, (), True) == ("unknown", None)
    for clash in (failed, Receipt(*key, "done", "full"), Receipt("t", "r", "logs", "pending")):
        assert solve(key, ((done,), (clash,)), False) == ("conflict", None)
        assert solve(key, ((clash,), (done,)), True) == ("conflict", None)
