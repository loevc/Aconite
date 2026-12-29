"""LAB-353 排队时缓存过期或授权被撤回，模型还能启动吗？

hint 是排队前的估计。只进入一次 pin(scope, tokens, hint) 返回的上下文管理器。
它在进入时复核授权和缓存，并保证本次同步调用期间快照固定。退出时释放。
内部得到 None 表示撤权，立即返回 ("revoked", None)，不再调用其他回调。
PrefixHit(None, 0) 表示仍获授权但缓存未命中，允许按完整输入重新估价。

在上下文内仅调用一次 budget(完整输入长度, 实际命中, limits)，遵循 LAB-352。
若决策为 context 或 budget，返回 (决策, None)。若为 admit，在同一上下文
中调用一次 generate(tokens, 实际命中, 最新计划)，返回 ("admit", 回答字符串)。
输入和回调结果可信。正常、提前返回或回调异常时都要释放已取得的资源。
异常原样上抛，不自行重试。只处理同步字符串，不能将依赖缓存的迭代器带出。

提示：类比 Java try-with-resources 与 Go defer，思考谁拥有缓存块的使用权。
复盘：如果 generate 改为逐个 token 返回，函数返回时就释放缓存会有什么问题？
"""

from collections.abc import Callable
from contextlib import AbstractContextManager, contextmanager
from unittest.mock import Mock

from .prompt_cache import PROMPT, SCOPE, PrefixHit, PrefixScope, PrefillBudget, PrefillPlan

HOOK = "launch_prefill"
Tokens = tuple[int, ...]
Pin = Callable[[PrefixScope, Tokens, PrefixHit], AbstractContextManager[PrefixHit | None]]
Budget = Callable[[int, PrefixHit, PrefillBudget], PrefillPlan]
Generate = Callable[[Tokens, PrefixHit, PrefillPlan], str]


def solve(scope: PrefixScope, tokens: Tokens, hint: PrefixHit, limits: PrefillBudget,
          pin: Pin, budget: Budget, generate: Generate) -> tuple[str, str | None]:
    raise NotImplementedError("TODO LAB-353")


def check():
    hint = PrefixHit("long", 8)
    miss = PrefixHit(None, 0)
    short = PrefixHit("short", 4)
    limits = PrefillBudget(16, 3, 6, 51)
    failure = TimeoutError("中断")

    def exercise(actual, plan, answer, expected, order, bound=limits):
        events = []

        @contextmanager
        def lease():
            events.append("enter")
            try:
                yield actual
            finally:
                events.append("exit")

        pin = Mock(side_effect=lambda *_: lease())

        def budget(size, selected, supplied):
            events.append("budget")
            assert (size, selected, supplied) == (len(PROMPT), actual, bound)
            if plan is failure:
                raise failure
            return plan

        def generate(tokens, selected, current):
            events.append("generate")
            assert (tokens, selected, current) == (PROMPT, actual, plan)
            if answer is failure:
                raise failure
            return answer

        try:
            result = solve(SCOPE, PROMPT, hint, bound, pin, budget, generate)
        except TimeoutError as exc:
            assert exc is expected is failure
        else:
            assert result == expected
        pin.assert_called_once_with(SCOPE, PROMPT, hint)
        assert events == ["enter", *order, "exit"]

    priced, started = ["budget"], ["budget", "generate"]
    exercise(None, None, None, ("revoked", None), [])
    exercise(miss, PrefillPlan("budget", 12, 0, 0), None, ("budget", None), priced,
             PrefillBudget(16, 3, 6, 50))
    exercise(short, PrefillPlan("context", 8, 0, 0), None, ("context", None), priced,
             PrefillBudget(14, 3, 6, 51))
    exercise(miss, PrefillPlan("admit", 12, 3, 51), "冷启动", ("admit", "冷启动"), started)
    exercise(short, PrefillPlan("admit", 8, 4, 48), "", ("admit", ""), started)
    exercise(short, failure, None, failure, priced)
    exercise(short, PrefillPlan("admit", 8, 4, 48), failure, failure, started)
