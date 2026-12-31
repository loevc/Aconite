"""LAB-597 CAS 超时后，哪条审计记录能证明本次写入的结果？

固定一条补查任务的版本历史。每次成功提交恰好把版本 v 改为
v+1，失败不改变版本。每次 CAS 有唯一尝试号，区别于业务幂等键。
attempt 是已发送的 (尝试号, 预期旧版本, 意图, 动作, 回执)，
意图为 (幂等键, 下标)，动作是 append、clear 或 retry。
append 携带 (下标, 增量或无解 None)，其他动作的回执为 None。

audit 是只记录成功提交的一次性流，格式与 attempt 相同，字段
格式可信。允许乱序、缺失和完全相同的重复记录。每个旧版本
只能有一个赢家，每个尝试号只能绑定一条完整记录（包括已知的
attempt）。违反任一约束抛 ValueError，必须检查到流末尾，
包括与本次请求无关的冲突。单练无需完成 LAB-596。

若能证明本次尝试成功，返回 "committed"。若能证明其他尝试
已占用本次预期旧版本，返回 "rejected"。证据不足返回 "unknown"。
无论结论如何都不能重发。M 条记录，期望时间 O(M)，空间 O(M)。
版本号可达 10**15。只读内存数据。

提示　类比 Java 服务的审计表，两条唯一索引约束不同的列。
复盘　为何看见更晚的版本，甚至看见完全一样的业务动作，
仍可能无法证明这次 CAS 成功？
"""

from collections.abc import Iterable

HOOK = "resolve_quote_commit"
Attempt = tuple[str, int, tuple[str, int], str, tuple[int, int | None] | None]


def solve(attempt: Attempt, audit: Iterable[Attempt]) -> str:
    raise NotImplementedError("TODO LAB-597")


def check():
    key = ("job-7", 4)
    target = ("a", 8, key, "append", (4, None))
    peer = ("b", *target[1:])
    later = ("c", 10**15, ("job-8", 4), "clear", None)
    assert solve(target, iter(())) == "unknown"
    assert solve(target, iter((later, later))) == "unknown"
    assert solve(target, iter((later, target, target))) == "committed"
    assert solve(target, iter((peer, later, peer))) == "rejected"
    assert solve(target, iter((("d", 8, key, "retry", None),))) == "rejected"

    def reject(*rows):
        try:
            solve(target, iter(rows))
        except ValueError:
            return
        raise AssertionError(f"审计冲突未识别 {rows}")

    reject(target, peer)
    reject(("a", 8, key, "append", (4, 0)))
    reject(("a", 9, *target[2:]))
    reject(("a", 8, ("job-8", 4), *target[3:]))
    reject(peer, later, ("d", *later[1:]))
    reject(target, later, ("c", 9, *later[2:]))
