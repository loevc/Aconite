"""LAB-437 每条流都能单独恢复，整份诊断上下文就能发布吗？

current 是提交瞬间的全部流，base 是准备时读取的快照。每条流的状态为
(恢复代号, 游标, 消息回执表)。prepared 保存各流在 base 上独立调用
LAB-436 得到的 (状态, 代号, 游标, 回执表)，单流计算可信，但可能缺项、
多项或失败。edges 沿用 LAB-421，涉及的流都在 current 中。

模拟一次原子发布，返回 (状态, 全部可见流)。按以下优先级裁决。
1. base 与 current 有任何不同，包括仅新增回执，返回 stale。
2. prepared 的流名集合与 current 不同，或有任一状态不是 restored，
   返回 incomplete。游标不变的流也必须参与。
3. 对每条 Dependency，若候选 stream 保留了 position，却没有在候选
   source 保留到 required，返回 broken。不得自行缩短候选或部分发布。
4. 否则返回 published，整体替换为候选状态，去掉各流的状态标签。
失败时完整保留 current。不得修改输入，输出外层字典及各回执表均须
独立于输入。位置可达 10**15，不要展开区间。

提示　类比 Java 服务在一个事务里校验读过的数据，再切换整份快照。
把工具流先回退而保留旧报告，会让 Agent 引用已经不可见的证据。
复盘　发布成功后响应丢失，怎样区分自己的重试和其他人发起的新恢复？
"""

from .context_checkpoint import Dependency

HOOK = "publish_replay_restore"
Receipts = dict[tuple[str, int, int], tuple[int, int]]
Snapshot = dict[str, tuple[int, int, Receipts]]
Prepared = dict[str, tuple[str, int, int, Receipts]]


def solve(current: Snapshot, base: Snapshot, prepared: Prepared,
          edges: tuple[Dependency, ...]) -> tuple[str, Snapshot]:
    raise NotImplementedError("TODO LAB-437")


def check():
    from copy import deepcopy

    a, b = ("A", 1, 0), ("B", 2, 0)
    n = 10**15
    base = {"tool": (2, n, {a: (1, 3)}), "note": (7, 4, {})}
    current = deepcopy(base)
    ready = {"note": ("restored", 8, 3, {}), "tool": ("restored", 3, 3, {a: (1, 3)})}
    edge = Dependency("note", 3, "tool", 3)
    original = deepcopy((current, base, ready))
    status, visible = solve(current, base, ready, (edge, edge, Dependency("note", 4, "tool", n)))
    assert status == "published" and visible == {"tool": (3, 3, {a: (1, 3)}), "note": (8, 3, {})}
    visible["tool"][2].clear()
    visible.clear()
    broken = {**ready, "tool": ("restored", 3, 2, {})}
    assert solve(current, base, broken, (edge,)) == ("broken", current)
    for batch in ({"tool": ready["tool"]}, {**ready, "extra": ready["note"]},
                  {**broken, "note": ("fenced", 7, 4, {})}):
        assert solve(current, base, batch, (edge,)) == ("incomplete", current)
    assert (current, base, ready) == original
    current["tool"][2][b] = (2, 3)
    status, visible = solve(current, base, ready, (edge,))
    assert status == "stale" and visible == current
    visible["tool"][2].clear()
    visible.clear()
    assert current["tool"][2] == {a: (1, 3), b: (2, 3)}
    assert solve(current, base, {}, ()) == ("stale", current)
    assert solve({}, {}, {}, ()) == ("published", {})
