"""LAB-422 只恢复指定报告时，最少需要从归档补读哪些记录？

durable 和 ceiling 为各流的本地连续前缀长度、可补齐的最大连续前缀长度。
键集合相同，0 <= durable[s] <= ceiling[s]。targets 给出要恢复到的
非负位置，未指定的流初始需求为零。所有流名可信，事件从 1 开始。
Dependency(stream, position, source, required) 表示保留 stream 第 position
条必须同时保留 source 的前 required 条。依赖来自无环历史，可乱序或重复。

每个目标都要保留完整前缀，并递归满足其中全部事件的依赖。已经落盘的
事件也要检查依赖，但无需恢复超出需求的本地后缀。若任一必要位置超出
可补齐范围，返回 None，不给部分计划。否则按流名字典序返回最小补读计划，
每项为 (流名, 起点, 终点)，两端均包含，每条流至多一项。无需补读返回 ()。

不要修改输入，不依赖 LAB-421。位置可达 10**15。n 条流、m 条依赖，
目标时间 O((n+m) log(n+m+1))，禁止逐条展开日志。
提示　类比 Go 消费者按需回放事件。区分“已经持有”和“必须恢复”两个位置。
一条流被多个下游需要时，怎样只检查新进入需求范围的依赖？
复盘　为什么按流名排序的补读清单不能直接当作事件执行顺序？
"""

from .context_checkpoint import Dependency

HOOK = "plan_prefix_fetch"


def solve(durable: dict[str, int], ceiling: dict[str, int], targets: dict[str, int],
          edges: tuple[Dependency, ...]) -> tuple[tuple[str, int, int], ...] | None:
    raise NotImplementedError("TODO LAB-422")


def check():
    n = 10**15
    local = {"t": 2, "a": 1, "r": 5, "x": 0}
    cap = {"t": n, "a": 7, "r": 5, "x": 2}
    edges = (Dependency("a", 4, "t", n), Dependency("r", 3, "a", 2),
             Dependency("r", 4, "x", 1), Dependency("x", 1, "a", 5),
             Dependency("r", 5, "t", n + 1), Dependency("r", 1, "t", 2))
    assert solve(local, cap, {}, edges) == ()
    assert solve(local, cap, {"r": 1}, edges) == ()
    assert solve(local, cap, {"r": 3}, edges) == (("a", 2, 2),)
    assert solve(local, cap, {"r": 5}, edges) is None
    assert solve(local, cap, {"x": 3}, edges) is None
    targets = {"r": 4, "a": 3}
    for order in (edges, edges[::-1], edges + edges):
        assert solve(local, cap, targets, order) == (("a", 2, 5), ("t", 3, n), ("x", 1, 1))
    assert local == {"t": 2, "a": 1, "r": 5, "x": 0}
    assert targets == {"r": 4, "a": 3}
