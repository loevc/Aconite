"""LAB-227 保存后没有收到回执，哪些工作已经被覆盖？

before 是发起写入时的正版本号，wanted 是尝试保存的进度，after 和 stored 来自
新进程重读。两个游标结构合法，属于同一确定性计划，按首次出现序号记录证据。
版本回退，或两份证据在共同探测过的范围内不完全一致，返回 "conflict"。
共同范围是 [0, 两个 offset 的较小值)，必须双向比较，包括缺失和首次序号不同。
若版本未变却已经达到或超过目标进度，也返回 "conflict"（本次目标严格领先旧进度）。
其余情况，落盘进度达到或超过目标返回 "covered"，否则返回 "resume"。
本题只决定动作。resume 表示从最新存档继续，不允许旧提案直接覆盖数据库。

提示：类比 Go 客户端请求超时后的对账。covered 能证明任务进度，能证明写入者身份吗？
复盘：为什么长批次多出一条证据，有时正常，有时却必须报警？
"""

from .plan_scan import Cursor
from .scan_store import LONG, SHORT

HOOK = "reconcile_scan"


def solve(before: int, wanted: Cursor, after: int, stored: Cursor) -> str:
    raise NotImplementedError("TODO LAB-227")


def check():
    old = Cursor(2, ((0, 0),))
    assert solve(1, SHORT, 1, old) == "resume"
    assert solve(1, SHORT, 2, SHORT) == "covered"
    assert solve(1, SHORT, 3, LONG) == "covered"
    assert solve(1, LONG, 2, SHORT) == "resume"
    assert solve(2, SHORT, 1, old) == "conflict"
    assert solve(1, SHORT, 1, SHORT) == "conflict"
    assert solve(1, SHORT, 2, Cursor(4, ((0, 0), (1, 3), (2, 2)))) == "covered"
    for bad in (Cursor(4, ((0, 0),)), Cursor(4, ((0, 1), (2, 2))),
                Cursor(4, ((0, 0), (1, 1), (2, 2)))):
        assert solve(1, SHORT, 2, bad) == "conflict"
        assert solve(1, bad, 2, SHORT) == "conflict"
