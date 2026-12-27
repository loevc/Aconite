"""LAB-196 迟到的扩量建议能不能重新打开已回滚的流量？

Release 中 revision 是当前版本，percent 为新计划占比，floor 是仍能沿用 new
绑定的最低创建版本。输入状态有效。先校验 action，仅接受 expand、rollback、hold，
未知值抛 ValueError。base 与当前版本不等时忽略消息，返回原状态。
匹配时消费一个版本号（加一），即使 hold 或已达上限也要消费。
expand 增加 25 个百分点，封顶 100，保留 floor。hold 保留占比和 floor。
rollback 将占比归零，floor 提升到这次更新后的版本。返回 Release。

提示：类比 Java 乐观锁。相同版本的两份建议只能接受第一份。
复盘：为什么仅看当前占比无法区分首次扩量和回滚后再次扩量？
"""

from .session_rollout import Advice, EXPAND, Release, START, STOP

HOOK = "apply_advice"


def solve(current: Release, message: Advice) -> Release:
    raise NotImplementedError("TODO LAB-196")


def check():
    stopped = Release(8, 0, 8)
    assert solve(START, STOP) == stopped
    assert solve(stopped, EXPAND) == stopped
    assert solve(stopped, Advice(9, "rollback")) == stopped
    assert solve(stopped, Advice(8, "expand")) == Release(9, 25, 8)
    assert solve(Release(9, 95, 8), Advice(9, "expand")) == Release(10, 100, 8)
    assert solve(Release(9, 100, 8), Advice(9, "expand")) == Release(10, 100, 8)
    assert solve(START, Advice(7, "hold")) == Release(8, 20, 0)
    try:
        solve(START, Advice(6, "force"))
    except ValueError:
        return
    raise AssertionError("未知操作应拒绝")
