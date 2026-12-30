"""LAB-460 审阅者刚选好冲突处理方式，当前稿又变了，哪些裁决仍有效？

base、current、proposal 是同一任务最新的三份清单，沿用 LAB-459，
按版本非递减排列。conflicts 是本轮三方合并返回的完整冲突版本元组，
升序且不重复。saved 按版本保存上次审阅时的 (原稿组, 当前组, 提议组,
选择)，选择为 current 或 proposal。每组为该版本按原顺序出现的全部
状态字符串组成的元组，空元组表示删除或缺失。输入可信。

返回 (可复用裁决字典, 待审版本元组, 作废版本元组)。
仅当版本仍有冲突，且三组与上次审阅时分别完全相同，才复制该版本的
完整裁决到新字典。任一方变动都需重新审阅，即使选中方没有变化。
当前冲突中未复用的全部待审。旧裁决中未复用的全部作废，包括冲突已经
消失的版本。两份版本元组均升序，同一版本可能同时待审和作废。

不得修改输入或直接合并稿件。版本允许跳号，不能逐号扫描或为每个冲突
反复遍历全文。提示　类比 Java 审批记录绑定的业务快照。把三组混成
集合会丢掉角色、顺序和重复次数，旧选择可能因此指向未经审阅的内容。
复盘　若某版本先被删除又恢复为相同内容，什么情况下还需要绑定修订代号？
"""

HOOK = "revalidate_audit_choices"
Rows = tuple[tuple[int, str], ...]
Group = tuple[str, ...]
Choices = dict[int, tuple[Group, Group, Group, str]]


def solve(base: Rows, current: Rows, proposal: Rows, conflicts: tuple[int, ...],
          saved: Choices) -> tuple[Choices, tuple[int, ...], tuple[int, ...]]:
    raise NotImplementedError("TODO LAB-460")


def check():
    n = 10**15
    base = ((2, "legacy"), (5, "pending"), (7, "legacy"), (n, "drift"))
    current = ((2, "drift"), (5, "legacy"), (5, "drift"), (8, "orphan"))
    proposal = ((5, "orphan"), (8, "legacy"), (n, "pending"))
    keep = (("legacy",), ("drift",), (), "proposal")
    saved = {n: (("legacy",), (), ("pending",), "proposal"),
             7: (("legacy",), ("pending",), (), "current"),
             5: (("pending",), ("drift", "legacy"), ("orphan",), "proposal"),
             2: keep}
    original = saved.copy()
    conflicts = (2, 5, 8, n)
    result = solve(base, current, proposal, conflicts, saved)
    assert result == ({2: keep}, (5, 8, n), (5, 7, n))
    result[0].clear()
    assert saved == original
    assert solve(base, current, proposal, conflicts, {}) == ({}, conflicts, ())
    assert solve((), (), (), (), saved) == ({}, (), (2, 5, 7, n))
    assert solve((), (), (), (), {}) == ({}, (), ())
    a, b = ((8, "orphan"),), ((8, "legacy"),)
    choice = {8: ((), ("orphan",), ("legacy",), "current")}
    reused = solve((), a, b, (8,), choice)
    assert reused == (choice, (), ()) and reused[0] is not choice
    for left, right in ((b, a), (a, b + b), (a + a, b)):
        assert solve((), left, right, (8,), choice) == ({}, (8,), (8,))
