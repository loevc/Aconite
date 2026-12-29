"""用同步迭代器记录模型拉取、交付、关闭与前缀释放的实际顺序。"""

from contextlib import contextmanager

from .prompt_cache import PROMPT, SCOPE, PrefixHit, PrefillBudget, PrefillPlan


@contextmanager
def scripted_stream(events, script):
    events.append("open")

    def pull():
        for item in script:
            events.append("pull")
            if isinstance(item, BaseException):
                raise item
            yield item
        events.append("eof")

    source = pull()
    try:
        yield source
    finally:
        source.close()
        events.append("close")


def drain_scene(policy, case):
    if case == "trace-drain-demo":
        return ("模型依次准备输出「磁」「盘」「满」。读者收到「盘」后停止。",
                "请预测拉取次数。输出流和缓存谁应先释放？")
    if policy.drain_tokens is None:
        raise ValueError("需要 LAB-354")
    events = []
    failure = TimeoutError("第三次拉取超时")
    script = ("磁", "盘", failure if case == "trace-drain-error" else "满")
    limit = 2 if case == "trace-drain-limit" else 3
    expected = ["open", "pull", "磁", "pull", "盘"]

    def emit(token):
        events.append(token)
        return not (case == "trace-drain-stop" and token == "盘")

    def consume(bound):
        return policy.drain_tokens(scripted_stream(events, script), bound, emit)

    if case == "trace-drain-flow":
        if policy.launch_prefill is None:
            raise ValueError("需要 LAB-353")
        hint = PrefixHit("tools", 8)
        plan = PrefillPlan("admit", 4, 3, 35)

        @contextmanager
        def pin(scope, tokens, estimate):
            events.append("pin")
            try:
                yield hint
            finally:
                events.append("release")

        def generate(tokens, hit, current):
            if (tokens, hit, current) != (PROMPT, hint, plan):
                raise ValueError("生成参数与锁定的前缀不符")
            return consume(current.output)

        result = policy.launch_prefill(SCOPE, PROMPT, hint, PrefillBudget(16, 3, 6, 38),
                                       pin, lambda *_: plan, generate)
        if result != ("admit", "limit") or events != ["pin", *expected, "pull", "满", "close", "release"]:
            raise ValueError("消费期间保持缓存有效，先关闭流再释放缓存")
        return (" → ".join(events),)

    try:
        reason = consume(limit)
    except TimeoutError as exc:
        if exc is failure and events == [*expected, "pull", "close"]:
            return ("第三次拉取超时，已关闭流并向上层传递原异常。",)
        raise
    wanted = "cancel" if case == "trace-drain-stop" else "limit"
    if case == "trace-drain-error" or events != [*expected, "close"] or reason != wanted:
        raise ValueError("检查交付顺序、停止原因和多余拉取")
    return (" → ".join(events), f"停止原因 {reason}")
