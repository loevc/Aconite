"""LAB-459 模型修订期间，另一位审阅者也改了清单，怎样避免覆盖对方？

base 是双方读到的共同原稿，current 是当前保存稿，proposal 是模型基于
base 生成的完整修订稿。三者都已通过 LAB-455，按版本非递减排列。
同一版本的全部状态组成一组，顺序和重复次数都重要，缺组表示该版本
没有披露项。模型删掉的行若被误当成未修改，过期异常会重新出现在报告里。

按版本独立比较三份稿件。只有一方改动时取该方的整组结果。双方改成
相同内容时只保留一份。双方都没改则沿用原组。双方都改且结果不同，
包括一方删除而另一方修改，记为冲突。新增版本同样适用这些规则。

返回 (状态, 清单, 冲突版本元组)。有冲突时返回 conflict、完整 current
和全部冲突版本，升序且不重复，不发布任何局部合并结果。否则返回
merged、按版本升序拼接的完整清单和空元组。输入可信，不得逐号扫描。
合并只处理并发修改，仍须用 LAB-454 对照最新证据核实清单。

提示　类比 Git 三方合并。先找出每个业务键相对共同原稿的变化。
把行直接转成版本到状态的字典会丢掉什么？
复盘　审阅者解决冲突期间，当前稿又变了。怎样防止旧的冲突裁决覆盖新修改？
"""

HOOK = "merge_audit_drafts"
Rows = tuple[tuple[int, str], ...]


def solve(base: Rows, current: Rows, proposal: Rows) -> tuple[str, Rows, tuple[int, ...]]:
    raise NotImplementedError("TODO LAB-459")


def check():
    a, b, c = (2, "legacy"), (5, "drift"), (9, "pending")
    x, y, z = (2, "orphan"), (5, "pending"), (9, "drift")
    far = (10**15, "mismatch")
    base = (a, b, c)
    assert solve((), (), ()) == ("merged", (), ())
    assert solve(base, (x, b, c), (a, y, far)) == ("merged", (x, y, far), ())
    assert solve(base, (b, c), (a, b, z)) == ("merged", (b, z), ())
    assert solve(base, (), ()) == ("merged", (), ())
    assert solve((), (a, a), (a, a, far)) == ("merged", (a, a, far), ())
    assert solve((a, a, b), (a, b), (a, a, y)) == ("merged", (a, y), ())
    assert solve((), (a,), (x,)) == ("conflict", (a,), (2,))
    assert solve(base, (x, b), (b, z, far)) == ("conflict", (x, b), (2, 9))
    assert solve((a,), (a, x), (x, a)) == ("conflict", (a, x), (2,))
    assert solve((b,), (y, y), (y,)) == ("conflict", (y, y), (5,))
