"""LAB-450 审计快照拖慢 WAL 回写时，还应启动新的长审计吗？

sample 是 SQLite PRAGMA wal_checkpoint(PASSIVE) 的三元组
(忙标志, WAL 总帧数, 已回写帧数)。忙标志为 0 时仍可能有积压。
paused 表示此前是否暂停接纳新审计。低、高阈值满足 0 <= low < high。
返回 (动作, 下一轮暂停标志, 未回写帧数或 None)。按以下顺序处理。

1. 忙标志非零、任一帧数为负或已回写超过总数，本轮返回 defer，
   保留此前暂停标志，帧数返回 None。缺测不能当作积压已经清零。
2. 有效样本按本次未回写帧数判断。达到或超过 high 暂停，降至 low
   或以下恢复。两者之间沿用此前状态。暂停时返回 pause，否则返回 admit。
   动作仅针对新审计，不能中断正在生成的报告。

不得访问数据库或修改输入。提示　类比 Go 服务根据队列深度设置高低
水位。帧数是本次采样值，不能把相邻两次总帧数的差当作积压。
复盘　如果某个读者长期不退出，只暂停新审计能解决问题吗？怎样缩短
读事务，同时保证后续报告仍使用同一份证据？
"""

HOOK = "gate_audit_pressure"


def solve(paused: bool, sample: tuple[int, int, int], low: int,
          high: int) -> tuple[str, bool, int | None]:
    raise NotImplementedError("TODO LAB-450")


def check():
    middle = (0, 13, 10)
    assert solve(False, middle, 2, 5) == ("admit", False, 3)
    assert solve(False, (0, 15, 10), 2, 5) == ("pause", True, 5)
    assert solve(True, middle, 2, 5) == ("pause", True, 3)
    assert solve(True, (0, 12, 10), 2, 5) == ("admit", False, 2)
    assert solve(True, (0, 0, 0), 0, 1) == ("admit", False, 0)
    assert solve(False, (0, 100, 1), 0, 1) == ("pause", True, 99)
    for state in (False, True):
        for sample in ((1, 9, 9), (1, 20, 1), (0, -1, -1), (0, 3, -1), (0, 2, 3)):
            assert solve(state, sample, 2, 5) == ("defer", state, None)
