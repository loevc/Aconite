"""LAB-552 报告里哪些证据可以标成“必须复查”？

left、right 将两侧全局唯一的非负证据编号映射到正整数复查费。
pairs 列出全部互异的 (左编号, 右编号) 矛盾对。每对至少复查一个
端点，同一编号只付费一次。shares 是与 pairs 对齐的非负整数份额，
每个编号负担的总份额不超其费用，且已保证份额总和等于最低费用。
零份额的矛盾仍须覆盖。单练无需完成 LAB-550 或 LAB-551。

返回三个 frozenset 组成的元组，依次包含所有最低费用计划都复查、
只有部分最低费用计划复查、没有最低费用计划复查的编号。包括孤立
编号。分类不受同价时的选取偏好或上游给出的最优份额分配影响。

不得修改输入。时间和空间均为 O(编号数 + 矛盾对数)，禁止逐个编号
重跑优化。提示　类比 Go 服务同时维护依赖表和反向索引。在残量图
中，既要考虑从源点能走到哪里，也要考虑哪些点能走到汇点。矛盾对
正向容量无限，反向可撤回已分配份额。
复盘　两个编号都被标为可选，能否据此向用户承诺可以同时跳过？
"""

HOOK = "classify_peak_reviews"
Buckets = tuple[frozenset[int], frozenset[int], frozenset[int]]


def solve(
    left: dict[int, int], right: dict[int, int],
    pairs: tuple[tuple[int, int], ...], shares: tuple[int, ...],
) -> Buckets:
    raise NotImplementedError("TODO LAB-552")


def check():
    def run(left, right, pairs, shares, expected):
        before = left.copy(), right.copy()
        result = solve(left, right, pairs, shares)
        assert before == (left, right)
        assert isinstance(result, tuple) and all(isinstance(s, frozenset) for s in result)
        assert result == tuple(map(frozenset, expected))

    run({}, {}, (), (), ((), (), ()))
    run({0: 7}, {3: 2}, (), (), ((), (), (0, 3)))
    run({8: 3}, {2: 3}, ((8, 2),), (3,), ((), (2, 8), ()))
    pairs = ((1, 3), (2, 3), (2, 4))
    run({1: 2, 2: 1}, {3: 1, 4: 1}, pairs, (1, 0, 1), ((3,), (2, 4), (1,)))
    run({1: 1, 2: 1}, {3: 1, 4: 2}, pairs, (1, 0, 1), ((2,), (1, 3), (4,)))
    for shares in ((1, 0, 1), (0, 1, 1)):
        run({1: 1, 2: 2}, {3: 1, 4: 1}, pairs, shares, ((3, 4), (), (1, 2)))
    run({1: 1, 2: 1}, {3: 2, 4: 1}, pairs, (1, 1, 0), ((1, 2), (), (3, 4)))
    run({1: 1, 2: 1}, {3: 1, 4: 1}, pairs, (1, 0, 1), ((), (1, 2, 3, 4), ()))
