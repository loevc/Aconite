"""LAB-471 两个诊断分支从同一检查点出发，汇总时要付两次旧账吗？

各分支已像 LAB-470 那样把证据转换到同一批次和快照。size 是批次
行数，首错候选为 0 到 size，size 表示全部成功。reports 是单次迭代器，
每项为 (分支名, 下界, 上界, 账单)。分支名唯一，闭区间合法。账单是
(全局试写编号, 费用) 的元组，含继承的历史和超时记录。编号与费用为正整数。

返回 (共同候选区间或 None, 总费用, 冲突分支对或 None)。无报告时
候选为 (0, size)。每个试写编号只计费一次，不同编号即使金额相同也
分别计费。同一编号出现不同金额时抛出 ValueError，不得猜测账单。

若所有报告无法同时成立，停止给出候选区间，返回冲突分支对
(给出最大下界的分支, 给出最小上界的分支)。界值并列时分别选
名称字典序最小的分支。仍须读完所有报告，计费并检查金额冲突。
有共同候选时返回最窄的共同闭区间，冲突分支对为 None。

提示　类比 Go 服务合并并行请求的追踪记录。请求身份与请求费用
能否互相替代？考虑如何一遍扫描同时保留两条边界各自的出处。
无需展开候选下标，额外空间仅与不同试写编号数有关。
复盘　如果只有各分支的累计费用，能否精确还原合并后的总费用？
"""

from collections.abc import Iterator

HOOK = "reconcile_probe_reports"
Report = tuple[str, int, int, tuple[tuple[int, int], ...]]


def solve(size: int, reports: Iterator[Report]) -> tuple[tuple[int, int] | None, int, tuple[str, str] | None]:
    raise NotImplementedError("TODO LAB-471")


def check():
    n = 10**15
    assert solve(n, iter(())) == ((0, n), 0, None)
    assert solve(0, iter((("a", 0, 0, ((1, 2),)),))) == ((0, 0), 2, None)
    rows = (("west", 1, 4, ((8, 3), (8, 3), (9, 4))),
            ("east", 4, 6, ((8, 3), (10, 4))))
    assert solve(6, iter(rows)) == ((4, 4), 11, None)
    assert solve(n, iter((("b", 2, n, ()), ("a", 1, 9, ())))) == ((2, 9), 0, None)
    conflict = (("z", 7, n, ((1, 5),)), ("y", 0, 3, ((2, 5),)),
                ("b", 8, 9, ((1, 5),)), ("a", 8, n, ()), ("c", 1, 3, ((3, 1),)))
    for stream in (iter(conflict), reversed(conflict)):
        assert solve(n, stream) == (None, 11, ("a", "c"))
    try:
        solve(n, iter((*conflict, ("late", 0, n, ((1, 6),)))))
    except ValueError:
        pass
    else:
        raise AssertionError("即使证据冲突，也不能漏掉后续账单矛盾")
