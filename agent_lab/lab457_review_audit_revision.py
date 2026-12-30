"""LAB-457 修订稿少了两处错误，却改坏了一条已核实的记录，能接受吗？

original 和 candidate 是通过 LAB-455 的两份完整异常清单，按版本非递减
排列，每行是 (版本, 状态)。before 和 after 是用同一份证据分别执行
LAB-454 得到的完整差异元组，每项为 (版本, 原因)。输入可信，可有跳号。

返回 (决策, 保留的清单, 下一轮仍需修订的版本元组)。版本按升序列出。
依次裁决，前面规则优先。
1. 修订后有任何原先无差异的版本出现差异，返回 regressed。
2. 对仍有差异的版本，若修订稿中该版本的整组状态与原稿不同，返回
   churn。组内顺序和重复次数都有意义，缺行按空组处理。即使错误码
   没变，也不能偷偷改写尚未修好的内容。
3. 修订后已无差异，返回 ready。否则，若没有消除任何差异，返回 stalled。
4. 其余返回 partial，允许在下轮保留已经修好的部分。

只有 ready 和 partial 采用修订稿，其余一律保留原稿。下一轮版本必须
对应实际保留的清单。不能拼接两版内容。目标时间为输入总行数的线性量级。
提示　类比 Java 服务按业务主键审查批量更新。仅比较错误数或最后一行
会漏掉什么？复盘　如果两次对账来自不同的证据快照，如何避免误判退步？
"""

HOOK = "review_audit_revision"
Rows = tuple[tuple[int, str], ...]


def solve(original: Rows, candidate: Rows, before: Rows,
          after: Rows) -> tuple[str, Rows, tuple[int, ...]]:
    raise NotImplementedError("TODO LAB-457")


def check():
    n = 10**15
    good = ((2, "legacy"), (5, "pending"), (n, "drift"))
    old = ((2, "legacy"), (5, "drift"), (5, "pending"), (8, "orphan"))
    errors = ((5, "duplicate"), (8, "extra"), (n, "missing"))
    pending = (5, 8, n)
    assert solve(old, good, errors, ()) == ("ready", good, ())
    assert solve((), (), (), ()) == ("ready", (), ())
    assert solve(old, old, errors, errors) == ("stalled", old, pending)
    assert solve(old, good[1:], errors, ((2, "missing"),)) == ("regressed", old, pending)
    assert solve(good, old, (), errors) == ("regressed", good, ())
    assert solve(old, good[:2], errors, errors[2:]) == ("partial", good[:2], (n,))
    assert solve(old, old[:3], errors, errors[::2]) == ("partial", old[:3], (5, n))
    swapped = (old[0], old[2], old[1], good[2])
    assert solve(old, swapped, errors, errors[:1]) == ("churn", old, pending)
    assert solve(old, swapped[1:], errors, ((2, "missing"), errors[0])) == ("regressed", old, pending)
    assert solve(old, old[:2], errors, ((5, "changed"), errors[2])) == ("churn", old, pending)
    assert solve(old, good[:2] + ((n, "legacy"),), errors, ((n, "changed"),)) == ("churn", old, pending)
