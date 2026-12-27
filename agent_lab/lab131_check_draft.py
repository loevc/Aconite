"""LAB-131 · 给模型一条可操作的修改意见。

draft 是结构化提议，change 由运行时根据引用独立重算。返回首个问题码。
按以下顺序检查，多个错误只报最高优先级的一项。
1. change 为 None 表示引用无效，返回 refs。
2. cause 非空返回 cause。两个观测点不足以证明变化的原因。
3. metric 只允许 points 和 relative，其他返回 metric。
4. 要求相对变化但基准为零，返回 undefined。
5. amount 必须是严格的 int 并匹配指标的带符号数值，否则返回 amount。
   points 单位是一个百分点，relative 单位是 0.1%。
通过全部检查返回 ok。引用是否有效由上游判断，无需再次查行号。
提示　类比 Go 校验器的稳定错误码，模型下一轮会收到这个值。
复盘　为什么在数字正确时仍要拒绝“重启导致磁盘变化”？
"""

from .comparison import Change, Draft

HOOK = "check_draft"


def solve(draft: Draft, change: Change | None) -> str:
    raise NotImplementedError("TODO LAB-131")


def check():
    refs = (4, 7)
    down, zero = Change(-1, -63), Change(1, None)
    for metric, amount, cause, change, expected in (
        ("wrong", 1, "restart", None, "refs"), ("wrong", 1, "restart", down, "cause"),
        ("points", -1, "restart", down, "cause"), ("percent", 1, "", zero, "metric"),
        ("relative", 0, "", zero, "undefined"), ("points", 1, "", zero, "ok"),
        ("points", True, "", zero, "amount"), ("relative", 63, "", down, "amount"),
        ("relative", -63, "", down, "ok"), ("points", -1, "", down, "ok"),
        ("relative", 0, "", Change(0, 0), "ok"),
    ):
        draft = Draft(refs, metric, amount, cause)
        assert solve(draft, change) == expected, f"{draft} 预期 {expected}"
