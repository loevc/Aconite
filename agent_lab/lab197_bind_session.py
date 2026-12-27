"""LAB-197 扩量不打断会话，回滚后不复活旧绑定。

bucket 为外部稳定分配的桶号，必须是 0 到 99 的整数，拒绝 bool。
没有保存的绑定时，桶号严格小于当前百分比就选 new，否则选 old，记录当前版本。
已有 old 保持原绑定。已有 new 在创建版本低于 floor 或当前占比为零时，
改绑到当前版本的 old。其余情况保留原绑定，不按桶号重算。
桶号非法、保存的会话 ID 不匹配、arm 非 old/new、版本不在 0 到当前版本之间，
均抛 ValueError。即使已有绑定也需要检查桶号。版本已保证为整数。

提示：类比 Java 会话恢复。先确认缓存属于谁，再看它是否跨过一次回滚。
复盘：如果只保存 arm 而丢弃版本，离线期间发生的回滚还能识别吗？
"""

from dataclasses import replace

from .session_rollout import Binding, NEW, OLD, Release

HOOK = "bind_session"


def solve(current: Release, session: str, bucket: int, saved: Binding | None) -> Binding:
    raise NotImplementedError("TODO LAB-197")


def check():
    state = Release(9, 25, 8)
    assert solve(state, "x", 24, None) == Binding("x", "new", 9)
    assert solve(state, "x", 25, None) == Binding("x", "old", 9)
    assert solve(state, "s1", 0, OLD) == OLD
    assert solve(state, "s1", 0, NEW) == Binding("s1", "old", 9)
    active = replace(NEW, revision=8)
    assert solve(state, "s1", 99, active) == active
    assert solve(Release(9, 0, 8), "s1", 0, active) == Binding("s1", "old", 9)
    for bucket, saved in ((True, OLD), (-1, None), (100, NEW), (1, replace(OLD, session="x")),
                          (1, replace(OLD, revision=10)), (1, replace(NEW, revision=-1)),
                          (1, replace(NEW, arm="unknown"))):
        try:
            solve(state, "s1", bucket, saved)
        except ValueError:
            continue
        raise AssertionError("非法桶号或绑定未被拒绝")
