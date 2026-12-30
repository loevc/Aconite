"""LAB-458 证据刷新后，怎样更新原稿的差异基准？

old 和 new 是同一任务的两份完整证据快照，均按版本严格递增。
original 是未改动的原稿清单，版本非递减，可能重复。cached 是 LAB-454
在 old 上对 original 算出的准确差异，按版本升序，每版本最多一项。
所有输入均为 (版本, 状态或差异原因) 元组，可信且允许跳号。

返回原稿在 new 上的完整差异，供 LAB-457 与同一快照上的修订稿比较。
新增、消失或状态变化的版本都要重算。若没有变化，直接返回旧差异，
不要调用 compare。否则仅调用一次 LAB-454 的 compare，传入两个单次
迭代器，分别只含 new 和 original 中属于变化版本的行，保持原顺序与
重复次数。即使某一侧为空也要调用。删除的证据仍可能对应原稿里的误报。

替换所有变化版本的旧差异，包括重算后已无差异的版本。保留其他差异，
即使该版本在两份证据中都不存在。结果按版本升序，不修改输入，回调
异常原样传播。不得按版本号逐号扫描，也不能把整份清单交给回调重算。

提示　类比 Java 服务刷新缓存。先找失效的业务键，再考虑旧结果中哪些
必须移除。若跳过这一步，Agent 可能把新出现的异常归咎于本轮修订。
复盘　如果缓存对应的原稿也变了，只比较两份证据还足够吗？
"""

from collections.abc import Callable, Iterator

HOOK = "rebase_audit_diffs"
Row = tuple[int, str]
Rows = tuple[Row, ...]
Compare = Callable[[Iterator[Row], Iterator[Row]], Rows]


def solve(old: Rows, new: Rows, original: Rows, cached: Rows, compare: Compare) -> Rows:
    raise NotImplementedError("TODO LAB-458")


def check():
    n = 10**15
    old = ((2, "legacy"), (4, "drift"), (6, "pending"), (9, "verified"), (n, "orphan"))
    new = ((2, "legacy"), (4, "pending"), (7, "legacy"), (9, "drift"), (n, "orphan"))
    draft = ((1, "pending"), (4, "pending"), (6, "pending"), (7, "legacy"),
             (7, "drift"), (n, "orphan"))
    cached = ((1, "extra"), (2, "missing"), (4, "changed"), (7, "duplicate"))
    calls = []

    def compare(evidence, findings):
        assert iter(evidence) is evidence and iter(findings) is findings
        calls.append((tuple(evidence), tuple(findings)))
        return ((6, "extra"), (7, "duplicate"), (9, "missing"))

    assert solve(old, old, draft, cached, compare) == cached and not calls
    assert solve(old, new, draft, cached, compare) == (
        (1, "extra"), (2, "missing"), (6, "extra"), (7, "duplicate"), (9, "missing"))
    assert calls == [(new[1:4], draft[1:5])]
    calls.clear()

    def clean(evidence, findings):
        calls.append((tuple(evidence), tuple(findings)))
        return ()

    assert solve(old[:1], (), (), ((2, "missing"),), clean) == ()
    assert solve((), new[:1], draft[:1], ((1, "extra"),), lambda left, right: (
        (2, "missing"),)) == ((1, "extra"), (2, "missing"))
    assert solve((), old[3:4], (), (), clean) == ()
    assert calls == [((), ()), (old[3:4], ())]
    failure = RuntimeError("对账中断")

    def fail(evidence, findings):
        raise failure

    try:
        solve(old, new, draft, cached, fail)
    except RuntimeError as caught:
        assert caught is failure
    else:
        raise AssertionError("不能用过期差异掩盖重算失败")
