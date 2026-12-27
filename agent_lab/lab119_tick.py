"""LAB-119 · 推进单线程 Agent 的逻辑时钟。

调度器已移除过期项和刚被选中的作业。返回 (新时刻, 新服务量字典)，
保持 used 不变。chosen 有值时工具独占线程 cost 毫秒，即便超时也全额
计入所属工单，初始服务量为零。运行期间有新到达或越过开始截止时间都不停机。
chosen 为 None 时 remaining 非空且全在未来，直接跳到最早到达时刻，
空闲时间不计入任何工单。所有 cost 为正。不要读取系统时间或 sleep。
提示　类比 Go 测试里的虚拟时钟，分清墙上时间与线程忙碌时间。
复盘　如果失败免费，一个反复超时的工单会怎样影响 LAB-118？
"""

from .scheduler import Job

HOOK = "tick"


def solve(now: int, used: dict[str, int], chosen: Job | None,
          remaining: tuple[Job, ...]) -> tuple[int, dict[str, int]]:
    raise NotImplementedError("TODO LAB-119")


def check():
    a = Job("a", "A", "logs", 0, 3, 7)
    b = Job("b", "B", "disk", 4, 10, 2)
    c = Job("c", "A", "status", 6, 9, 1)
    used = {"A": 1}
    assert solve(2, used, a, (b, c)) == (9, {"A": 8})
    assert solve(4, used, b, ()) == (6, {"A": 1, "B": 2})
    end, result = solve(1, used, None, (c, b))
    assert end == 4 and result == {"A": 1} and result is not used
    assert used == {"A": 1}
