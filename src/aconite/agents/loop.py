"""ACN-006 只保留可观察的决策与结果。每次 run 使用独立预算。"""

import json
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from time import monotonic

from ..llm.client import LLMError
from ..tools.registry import Registry, ToolError
from .decision import Answer, Call, Observation, act
from .generation import GenerationTruncated

Policy = Callable[[str, tuple[Observation, ...]], Answer | Call]


@dataclass(frozen=True)
class Limits:
    steps: int = 12
    calls: int = 8
    repeats: int = 2
    retries: int = 1
    seconds: float = 60


@dataclass(frozen=True)
class Run:
    reason: str
    history: tuple[Observation, ...]
    answer: str = ""


def run(goal: str, decide: Policy, tools: Registry, allowed: frozenset[str],
        limits: Limits = Limits(), cancelled: Callable[[], bool] = lambda: False) -> Run:
    deadline = monotonic() + limits.seconds
    history = ()
    seen = Counter()
    failures = 0

    def stop() -> str:
        # 协作式取消只能在边界生效，阻塞的网络请求还需要自己的超时。
        if cancelled():
            return "cancelled"
        return "timeout" if monotonic() >= deadline else ""

    for step in range(1, limits.steps + 1):
        if reason := stop():
            return Run(reason, history)
        try:
            action = decide(goal, history)
        except GenerationTruncated:
            # 已经发生了模型调用。保留历史，避免把长度限制误作语法错误反复重试。
            return Run("output_truncated", history)
        except ValueError:
            failures += 1
            if failures > limits.retries:
                return Run("invalid_decision", history)
            continue
        except LLMError:
            return Run("model_error", history)
        if reason := stop():
            return Run(reason, history)
        if isinstance(action, Answer):
            return Run("answered", history, action.text)
        if len(history) >= limits.calls:
            return Run("call_limit", history)

        # 同一参数对象的键顺序不影响重复判断。动态状态工具可能需要额外版本号。
        key = (action.name, json.dumps(action.arguments, sort_keys=True))
        seen[key] += 1
        if seen[key] > limits.repeats:
            return Run("duplicate", history)
        try:
            observation = act(tools, allowed, action, step)
        except PermissionError:
            return Run("denied", history + (Observation(step, action, "拒绝访问", True),))
        except (ValueError, ToolError) as exc:
            # 只让模型重新决策，绝不在这里无条件重放有副作用的调用。
            failures += 1
            observation = Observation(step, action, str(exc), True)
        history += (observation,)
        if reason := stop():
            return Run(reason, history)
        if failures > limits.retries:
            return Run("retry_limit", history)
    return Run("step_limit", history)
