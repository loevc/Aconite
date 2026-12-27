"""LAB-201 用户说的“上次”是哪一轮？

current 是当前已核验的读数。history 乱序，可能含其他会话、草稿或重放记录。
只看同会话、同工单、同挂载点、严格早于当前轮且已交付的快照。
取其中轮次最大的那一轮。完全相同的副本可合并。该轮有冲突，或卷 ID 与当前不同，
都返回 None，不能继续往前找。没有候选也返回 None。容量和工具允许变化。
成功时返回对应的 Snapshot，不改输入。回合号使用 reading.turn。

提示：类比 SQL 查询，先想清楚哪些条件应该放在选出最大轮次之后。
复盘：为什么先按卷 ID 过滤可能会替用户换掉问题里的“上次”？
"""

from dataclasses import replace

from .disk_followup import BEFORE, HISTORIES, NOW, OLDER, Snapshot

HOOK = "prior_disk"


def solve(current: Snapshot, history: tuple[Snapshot, ...]) -> Snapshot | None:
    raise NotImplementedError("TODO LAB-201")


def check():
    assert solve(NOW, HISTORIES["prior-normal"]) == BEFORE
    assert solve(NOW, HISTORIES["prior-draft"]) == OLDER
    assert solve(NOW, HISTORIES["prior-remount"]) is None
    assert solve(NOW, HISTORIES["prior-conflict"] + (OLDER,)) is None
    assert solve(NOW, ()) is None
    foreign = replace(BEFORE, reading=replace(BEFORE.reading, ticket="DB-8"))
    future = replace(NOW, reading=replace(NOW.reading, turn=4))
    assert solve(NOW, (foreign, replace(BEFORE, mount="/backup"), future, NOW)) is None
    resized = replace(BEFORE, capacity=500, reading=replace(BEFORE.reading, tool="mirror"))
    assert solve(NOW, (resized, OLDER)) == resized
