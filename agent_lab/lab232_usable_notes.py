"""LAB-232 摘要的所有上游证据都还可用吗？

notes 属于同一任务，key 唯一，顺序任意。active 给出每项当前连续授权的起始轮次。
仅考虑 1 到 now 轮的记录。原始观察必须有 source、无 parents，且采集时已处于当前
连续授权期间。派生记录必须无 source、有至少一个父项。所有父项都要可用，
且产生时间不得晚于子项。同轮引用允许。缺失、环、非法结构及其下游均不可用。
返回所有可用 key 的 frozenset。只读输入，避免受 Python 递归深度限制。

提示：类比 Go 构建依赖图。想想哪些节点能够独立成立，哪些必须等待全部输入。
复盘：旧摘要在第 3 轮被重新转述，是否足以切断和第 1 轮日志的关系？
"""

from .clarify import Option
from .scope_history import LOG, LOOP, NOTES, STATUS, Note

HOOK = "usable_notes"


def solve(notes: tuple[Note, ...], active: dict[Option, int], now: int) -> frozenset[str]:
    raise NotImplementedError("TODO LAB-232")


def check():
    current = {LOG: 3, STATUS: 1}
    keys = solve(NOTES, current.copy(), 3)
    assert isinstance(keys, frozenset) and keys == {"health", "fresh", "update"}
    assert solve(NOTES, {LOG: 1, STATUS: 1}, 3) == {n.key for n in NOTES}
    assert solve(NOTES, {STATUS: 1}, 2) == {"health"}
    bad = LOOP + (
        Note("child", 3, parents=("x",)), Note("orphan", 3, parents=("lost",)),
        Note("both", 3, LOG, ("health",)), Note("empty", 1), Note("future", 4, LOG),
        Note("before", 2, parents=("fresh",)), Note("zero", 0, STATUS),
    )
    assert solve(bad + NOTES, current, 3) == keys
    chain = tuple(Note(str(i), 1, parents=(str(i - 1),)) for i in range(1200, 0, -1))
    assert len(solve(chain + (Note("0", 1, STATUS),), {STATUS: 1}, 1)) == 1201
