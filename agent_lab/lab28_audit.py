"""LAB-28 · 关联同一执行步骤的审计事件。

只检查进入最终授权关口后的事件。step 是本次运行的正整数决策编号。
同一步工具名必须一致，合法阶段序列只有 check → denied 或
check → dispatch → success / failure。任意重复、乱序、未知阶段和缺失都算异常。
不同步骤可交错，按事件出现顺序判定各自的序列。返回所有异常步骤编号的升序元组，
不补猜未出现的编号。不要用工具名分组，同一工具可能重试。
提示　类比按 trace 内的 span ID 关联日志，步骤间交错不代表步骤内乱序。
复盘　完全没有留下任何记录的一次工具调用，能通过这份审计流发现吗？
"""

from .runtime import Audit

HOOK = "audit"


def solve(events: tuple[Audit, ...]) -> tuple[int, ...]:
    raise NotImplementedError("TODO LAB-28")


def check():
    assert solve(()) == (), "空日志"
    valid = (Audit(2, "a", "check"), Audit(4, "a", "check"), Audit(2, "a", "dispatch"),
             Audit(4, "a", "denied"), Audit(2, "a", "failure"), Audit(9, "b", "check"),
             Audit(9, "b", "dispatch"), Audit(9, "b", "success"))
    assert solve(valid) == (), "交错、重试和编号空洞"
    assert solve(valid[:-1]) == (9,), "缺少终态"
    assert solve(valid + (valid[-1],)) == (9,), "重复终态"
    changed = (Audit(1, "a", "check"), Audit(1, "b", "denied"))
    assert solve(changed) == (1,), "不能切换工具"
    bad = (Audit(7, "a", "success"), Audit(3, "a", "check"), Audit(3, "a", "unknown"))
    assert solve(bad) == (3, 7), "按编号排序"
    assert solve(valid + (Audit(4, "a", "dispatch"),)) == (4,), "拒绝后执行"
    assert solve((valid[2], valid[0], valid[4])) == (2,), "阶段乱序"
