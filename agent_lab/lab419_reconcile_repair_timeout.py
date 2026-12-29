"""LAB-419 修复响应超时，怎样从有限的提交日志判定结果？

request 为 (请求编号, 预期版本, 有序替换路径)。同一工单每次成功提交
恰好让版本加一，提交时原子检查预期版本和请求编号。超时不取消请求。
current 是权威版本。日志副本声明保留闭区间 [first, last] 内的全部成功
记录，每行是 (提交后版本, 请求编号, 有序路径)，可乱序、重复投递。
保证 1 <= first <= last <= current，编号与路径类型可信。

按以下优先级返回一个决策，不执行写入。
1. "conflict"　忽略窗口外记录后，若同版本内容不一致、同一请求编号
   出现在多个版本，或目标编号对应的提交版本不是预期版本加一、路径
   不同，拒绝采信。相同记录的重复投递无害。检查完整窗口再决定。
2. "gap"　声明的窗口内有版本缺行，不能采信不完整的日志。
3. "wait"　current 小于预期版本，或目标提交版本已经到达但日志仍落后。
4. "retry"　current 等于预期版本。只能用原编号和原参数重试，
   服务端仍须执行幂等检查与版本校验。
5. "unknown"　目标提交版本早于保留窗口，不能推断原请求失败。
6. 目标提交版本在完整窗口内，属于原请求返回 "applied"，否则
   返回 "superseded"。历史成功不代表当前仍在使用该组引用。

提示　类比 Go 消费者核对日志水位。用不同版本的数量检查完整性，
不要遍历可能极大的版本跨度。复盘时解释为何相同路径不能代替请求编号。
"""

HOOK = "reconcile_repair_timeout"


def solve(request: tuple[str, int, tuple[str, ...]], current: int, first: int, last: int,
          entries: tuple[tuple[int, str, tuple[str, ...]], ...]) -> str:
    raise NotImplementedError("TODO LAB-419")


def check():
    path = ("a", "m", "b")
    request = ("op", 7, path)
    prev, own, later = (7, "prev", ("m",)), (8, "op", path), (9, "next", ("c",))
    assert solve(request, 9, 7, 9, (later, own, prev, own)) == "applied"
    assert solve(request, 9, 8, 9, ((8, "other", path), later)) == "superseded"
    assert solve(request, 9, 9, 9, (own, later)) == "unknown"
    assert solve(request, 9, 7, 7, (prev,)) == "wait"
    assert solve(request, 6, 6, 6, ((6, "p", path),)) == "wait"
    assert solve(request, 7, 6, 6, ((6, "p", path),)) == "retry"
    assert solve(request, 9, 7, 9, (own, own, later)) == "gap"
    assert solve(request, 10**15, 1, 10**15, (own,)) == "gap"
    for rows in ((own, (8, "other", path)), ((8, "op", path[::-1]),),
                 ((7, "op", path),), (own, prev, (9, "prev", ("m",)))):
        assert solve(request, 9, 7, 9, rows) == "conflict"
