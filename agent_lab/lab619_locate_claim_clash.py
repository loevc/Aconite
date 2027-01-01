"""LAB-619 一份报告不可能来自同一时点，最少指出哪几行就能说明问题？

windows 是按报告顺序给出的一次性流。每项是单独一行状态成立的
整数闭区间 (最早时点, 最晚时点)，或 None 表示该行从未成立。
区间非空，端点非负，可能很大。行号从 0 开始，重复内容也分别
编号。所有行基于同一段历史。无需完成 LAB-618。

若整份报告存在共同可行时点，返回 ()，空报告也如此。否则返回
一个没有共同可行时点的行号子集，按升序组成元组。先要求行数
最少，再取字典序最小的元组。端点相接仍可同时成立。这里只定位
矛盾，不判断哪行写错，也不删除记录。

N 行，目标时间和空间 O(N+1)。提示　类比 Go 服务核对多条记录的
有效期。若每行都曾有效，考虑最晚开始和最早结束的两行能说明
什么。要优先选较小行号，可以预先汇总每个后缀的端点极值。
复盘　按输入顺序发现的第一对冲突，为什么未必符合字典序要求？
"""

from collections.abc import Iterable

HOOK = "locate_claim_clash"
Window = tuple[int, int] | None


def solve(windows: Iterable[Window]) -> tuple[int, ...]:
    raise NotImplementedError("TODO LAB-619")


def check():
    def run(*windows):
        return solve(iter(windows))

    assert run() == ()
    assert run(None) == (0,)
    assert run((0, 3), (3, 9), (3, 3), (3, 3)) == ()
    assert run((0, 0), (1, 2), None, None) == (2,)
    assert run((2, 6), (0, 2), (6, 7), (8, 9)) == (0, 3)
    assert run((4, 9), (1, 3), (0, 0), (10, 11)) == (0, 1)
    assert run((0, 20), (9, 11), (10, 15), (1, 8)) == (1, 3)
    assert run((0, 10**15), (10**15 + 1, 10**16)) == (0, 1)
    wide = ((0, 4) for _ in range(10000))
    assert solve(wide) == ()
