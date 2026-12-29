"""LAB-352 前缀命中后，模型还能生成多少个 token？

size 是完整输入长度，hit 是 LAB-351 选出的缓存，limits 是本次请求预算。
所有数值必须是整数，排除 bool。size、points 非负，0 <= hit.reused <= size。
window、minimum 为正，requested >= minimum。hit.name 可信。非法抛 ValueError。

教学模型只有一个上下文窗口。完整输入和预留输出共同占用 window，复用部分
依然占位。另有独立的点数限制，每个复用输入 token 需要 1 点，每个新输入
token 需要 3 点，每个预留输出 token 需要 5 点。禁止截断输入或超额预留。

返回 PrefillPlan(decision, fresh, output, reserved)。fresh 始终表示未命中的输入
数量。窗口放不下完整输入和 minimum 时返回 "context"，优先于点数不足。
窗口足够但点数无法负担完整输入和 minimum 时返回 "budget"。拒绝时 output
和 reserved 都为 0。否则返回 "admit"，output 为同时符合窗口、点数和 requested
的最大整数输出长度，reserved 为该方案的输入和输出总点数。不要用浮点近似。

提示：类比 Go 服务中并行生效的容量上限和请求配额。分别推算各自的限制。
复盘：若命中信息在发起调用前失效，继续沿用先前的预留点数有什么风险？
"""

from dataclasses import replace

from .prompt_cache import PrefixHit, PrefillBudget, PrefillPlan

HOOK = "budget_prefill"


def solve(size: int, hit: PrefixHit, limits: PrefillBudget) -> PrefillPlan:
    raise NotImplementedError("TODO LAB-352")


def check():
    hit = PrefixHit("tools", 8)
    miss = PrefixHit(None, 0)
    base = PrefillBudget(16, 3, 6, 38)
    assert solve(12, hit, base) == PrefillPlan("admit", 4, 3, 35)
    assert solve(12, hit, replace(base, points=35)) == PrefillPlan("admit", 4, 3, 35)
    assert solve(12, hit, replace(base, points=34)) == PrefillPlan("budget", 4, 0, 0)
    assert solve(12, miss, base) == PrefillPlan("budget", 12, 0, 0)
    assert solve(12, miss, replace(base, window=10, points=0)) == PrefillPlan("context", 12, 0, 0)
    assert solve(12, hit, replace(base, window=14)) == PrefillPlan("context", 4, 0, 0)
    assert solve(12, hit, replace(base, points=90)) == PrefillPlan("admit", 4, 4, 40)
    assert solve(12, hit, PrefillBudget(30, 3, 6, 90)) == PrefillPlan("admit", 4, 6, 50)
    assert solve(12, PrefixHit("full", 12), base) == PrefillPlan("admit", 0, 4, 32)
    assert solve(0, miss, PrefillBudget(1, 1, 1, 5)) == PrefillPlan("admit", 0, 1, 5)
    big = 2**54 + 1
    assert solve(0, miss, PrefillBudget(big, 1, big, 5 * big)) == PrefillPlan("admit", 0, big, 5 * big)

    def invalid(size, prefix, budget):
        try:
            solve(size, prefix, budget)
        except ValueError:
            return
        raise AssertionError("先验证输入长度、复用量和预算")

    for value in (-1, True, 1.0):
        invalid(value, miss, base)
        invalid(12, replace(hit, reused=value), base)
        for field in ("window", "minimum", "requested", "points"):
            invalid(12, hit, replace(base, **{field: value}))
    invalid(7, hit, base)
    invalid(12, hit, replace(base, window=0))
    invalid(12, hit, replace(base, minimum=0))
    invalid(12, hit, replace(base, requested=2))
