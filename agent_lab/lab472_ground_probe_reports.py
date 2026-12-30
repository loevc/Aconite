"""LAB-472 原始试写证据被撤回，两个互相引用的分支还能互相担保吗？

reports 沿用 LAB-471 的 (分支名, 首错下界, 首错上界, 账单)，名称唯一。
direct 是仍有独立证据的分支名集合，revoked 是已被明确撤销的分支。
proofs 将分支名映射到多组备选依据，每组是非空的分支名元组。
一组内必须全部可信，组间任选一组即可。没有备选组时只看独立证据。

从仍有独立证据的分支出发，反复确认能被完整依据支持的分支，直到
不再增加。明确撤销的分支永远不可信，即使另有依据。缺席的分支
不能提供支持。循环引用本身不能证明任何结论，但循环可由外部证据
启动。组内重复名称只代表同一个依赖。

按输入顺序返回报告元组。可信分支保留原报告，其余将区间放宽为
[0, size]，size 代表全部成功。所有分支的账单都原样保留，以免
LAB-471 合并时漏算费用。不得修改输入，无需完成上一题。

提示　类比 Go 任务调度器。一个依赖变为可信时，哪些备选组需要
重新检查？考虑队列和反向索引，避免递归深链或逐轮全表扫描。
复盘　若两个分支共享同一条已撤销的原始证据，为什么只删一份报告不够？
"""

HOOK = "ground_probe_reports"
Report = tuple[str, int, int, tuple[tuple[int, int], ...]]


def solve(size: int, reports: tuple[Report, ...], direct: set[str], revoked: set[str],
          proofs: dict[str, tuple[tuple[str, ...], ...]]) -> tuple[Report, ...]:
    raise NotImplementedError("TODO LAB-472")


def check():
    rows = tuple((name, i, i + 1, ((i + 1, 3),)) for i, name in enumerate("fedcba"))
    wide = tuple((name, 0, 6, bill) for name, _, _, bill in rows)
    direct = {"a", "b", "missing"}
    revoked = {"b"}
    proofs = {"b": (("a",),), "c": (("d",), ("a", "b")), "d": (("c",),),
              "e": (("missing",), ("a", "a")), "f": (("e", "d"),)}
    original = proofs.copy()
    assert solve(6, rows, direct, revoked, proofs) == (
        wide[0], rows[1], wide[2], wide[3], wide[4], rows[5])
    assert direct == {"a", "b", "missing"} and revoked == {"b"} and proofs == original
    assert solve(6, rows, direct, set(), proofs) == rows
    assert solve(6, rows, {"missing"}, set(), proofs) == wide
    assert solve(0, (), direct, revoked, proofs) == ()
    chain = tuple((str(i), 1, 1, ()) for i in reversed(range(2000)))
    links = {str(i): ((str(i - 1),),) for i in range(1, 2000)}
    assert solve(1, chain, {"0"}, set(), links) == chain
