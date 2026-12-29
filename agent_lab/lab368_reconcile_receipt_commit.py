"""LAB-368 写入超时后，何时才能断言旧登记已经失效？

base 是写入前读到的 (版本, 状态)，requests 是本次原子追加的非空请求元组。
二者可信，请求编号由调用方独占且不复用。observed 是同一任务的回读，
可能过时。版本单调递增，每次成功写入加一，issued 只追加。只返回字符串，
不得发送、重试或修改状态。登记成功仍不足以证明网关收到请求。

回读版本低于原版本时直接返回 "pending"。相同版本仅当整个状态不变时
返回 "pending"，否则 "review"。旧写入可能还在途中。

版本更高时检查历史。原 issued 必须是回读 issued 的完整前缀，回读中的
请求编号不能重复，违反任一条件返回 "review"。若本批编号全部缺席，返回
"superseded"，原版本已不能再写入。若原前缀之后紧接着本批完整请求，
顺序和租约全部相同，返回 "committed"。允许后续追加，允许 active、pages
和当前快照变化。其余情况均返回 "review"，包括仅部分出现或插在其他批次之后。

提示：类比 Java 乐观锁更新超时后回查流水。先画出两次读与一次写的可能顺序。
复盘：为什么只看 active 会让已经结束的请求被重复计费？
"""

from dataclasses import replace

from .report_receipts import PageLease, PageRequest, PageState

HOOK = "reconcile_receipt_commit"
Read = tuple[int, PageState]


def solve(base: Read, requests: tuple[PageRequest, ...], observed: Read) -> str:
    raise NotImplementedError("TODO LAB-368")


def check():
    old = PageRequest("old", PageLease("v", 0, 1, 2))
    a = PageRequest("a", PageLease("s", 0, 1, 9))
    b = PageRequest("b", PageLease("s", 1, 2, 9))
    c = PageRequest("c", PageLease("s", 2, 3, 9))
    state = PageState("s", (old,), (), ())
    base = (4, state)
    batch = (a, b)
    saved = replace(state, issued=(old, a, b), active=("a", "b"))
    assert solve(base, batch, base) == "pending"
    assert solve(base, batch, (3, replace(state, issued=()))) == "pending"
    assert solve(base, batch, (4, replace(state, snapshot="x"))) == "review"
    assert solve(base, batch, (5, state)) == "superseded"
    assert solve(base, batch, (5, replace(state, issued=(old, c)))) == "superseded"
    assert solve(base, batch, (5, saved)) == "committed"
    later = PageState("next", (old, a, b, c), (), ())
    assert solve(base, batch, (9, later)) == "committed"
    changed = replace(b, lease=replace(b.lease, expires=10))
    for history in ((), (c,), (old, a), (old, b, a), (old, a, changed), (old, c, a, b),
                    (old, a, c, b), (old, a, b, a), (old, c, c), (old, a, b, c, c)):
        assert solve(base, batch, (9, replace(state, issued=history))) == "review", history
