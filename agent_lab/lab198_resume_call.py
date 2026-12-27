"""LAB-198 在工具请求发出后切换计划。

order 是当前计划，元素为 direct 和 mirror，各一次。history 按发起顺序记录同一轮
每个已发请求的最新状态，可能来自此前的计划，不能假设它是当前顺序的前缀。
先校验整段记录。未知工具、重复工具、未知状态、pending 或 ok 后继续发起都抛 ValueError。
pending 表示尚未结算，返回 wait。ok 的读数仍然有效，返回 finish。
timeout 表示已终止，不会再收到结果。没有待处理或成功调用时，
按当前计划返回首个未发过的工具名，已全部尝试则返回 exhausted。

提示：像 Go 请求重试一样，把已经发出的事实和下一次调度的偏好分开。
复盘：如果超时只表示本地停止等待，哪些假设需要重新检查？
"""

from .partial_logs import ORIGINAL, SWAP
from .session_rollout import Dispatch, PENDING, TIMEOUT

HOOK = "resume_call"


def solve(order: tuple[str, ...], history: tuple[Dispatch, ...]) -> str:
    raise NotImplementedError("TODO LAB-198")


def check():
    direct = Dispatch("direct", "timeout")
    ok = Dispatch("mirror", "ok")
    assert solve(ORIGINAL, ()) == "direct"
    assert solve(SWAP, ()) == "mirror"
    assert solve(ORIGINAL, (PENDING,)) == "wait"
    assert solve(ORIGINAL, (ok,)) == "finish"
    assert solve(ORIGINAL, (TIMEOUT,)) == "direct"
    assert solve(SWAP, (direct,)) == "mirror"
    assert solve(ORIGINAL, (TIMEOUT, direct)) == "exhausted"
    assert solve(SWAP, (direct, ok)) == "finish"
    for invalid in ((TIMEOUT, ok), (PENDING, direct), (ok, direct),
                    (Dispatch("other", "ok"),), (Dispatch("direct", "lost"),)):
        try:
            solve(ORIGINAL, invalid)
        except ValueError:
            continue
        raise AssertionError("非法调用轨迹未被拒绝")
