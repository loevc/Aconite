"""LAB-609 至少哪些票号同时故障，才会让一条结论失去全部核验路径？

pending 是 (票号, 页号, 旧行号元组) 流。页号、旧行号各出现一次，
同一票号可负责多页。selected 是选中的待取页号元组。未选页不可用，
已选页在所属票号故障时不可用，其余已选页可用。未列入 pending 的
行已经就绪，票号故障不会影响它们。不实际取页，无需完成 LAB-608。

options 是一条结论的备选证据组流，每组是非空旧行号元组。组内
所有行都可用即可核验。现在允许任意多个票号同时故障。返回使所有
组都不可用的最少故障票号，按升序组成元组，同样短取字典序最小。
本来就无可用组（含空流）返回 ()，任何故障都无法阻断则返回 None。

两条流只能各读一次。总输入长度 N，组数 G ≤ 16，不同票号数 T。
目标时间 O(N + T log(T+1) + T·2^G·(G+1))，避免枚举票号子集。
提示　类比 Java 服务的多条回退路径。给每条可用路径分配一个位，
用位掩码记录同一票号能阻断哪些路径。相同掩码下需要保留几种方案？
复盘　优先挑影响路径最多的票号，为什么可能多选一个？
"""

from collections.abc import Iterable

HOOK = "minimum_ticket_cut"
Missing = tuple[str, int, tuple[int, ...]]


def solve(
    pending: Iterable[Missing], selected: tuple[int, ...], options: Iterable[tuple[int, ...]],
) -> tuple[str, ...] | None:
    raise NotImplementedError("TODO LAB-609")


def check():
    pages = (("z", 1, (0, 3)), ("z", 4, (1,)), ("b", 8, (2,)), ("a", 9, (4,)))

    def run(selected, options, expected):
        assert solve(iter(pages), selected, iter(options)) == expected

    run((), (), ())
    run((1,), ((0, 1), (2,)), ())
    run((1,), ((0,), (7, 8)), None)
    run((1, 4, 8), ((0, 3), (1, 2)), ("z",))
    run((1, 8), ((0, 1), (2, 7)), ("b",))
    run((1, 8, 9), ((0, 2), (2, 4), (0, 4)), ("a", "b"))
    run((1, 8, 9), ((0,), (2,), (4,)), ("a", "b", "z"))
    wide = tuple((str(i), i, (i,)) for i in range(80))
    run_wide = (tuple(range(40)), tuple(range(40, 80)))
    assert solve(iter(wide), tuple(range(80)), iter(run_wide)) == ("0", "40")
