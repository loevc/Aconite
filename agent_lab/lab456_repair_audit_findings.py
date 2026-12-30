"""LAB-456 模型交替犯两种错误，怎样结束无效修订？

generate(feedback) 返回一份清单文本，首次传 None。parse(text) 已绑定
上界与行数限制，返回 LAB-455 的 (错误码或 ok, 行号或 None, 清单元组)。
retries 是非负的额外生成次数。两种回调均由调用方提供，不接外部服务。

每轮生成一次，立即解析一次。返回 (终态, 生成次数, 清单元组)。
1. 解析 ok 时立即返回 parsed 和完整清单，仍需在下游对账。
2. 文档级错误的位置记为 0，行错误的位置为原行号。位置小于此前最大
   位置时返回 regressed。若同一位置的相同错误码已经出现，返回 cycle，
   包括中间出现过其他错误的情况。相同错误码移到更晚的行仍可继续。
3. 未触发以上条件且已无额外次数，返回 exhausted。
4. 否则下一轮只反馈 (错误码, 原行号或 None)，不附带原文或历史。
   所有失败终态返回空元组。回调异常原样传播，不再尝试。

提示　类比 Go 的重试中间件。文档级错误彼此同级，比较行号时要考虑
None。只记上一轮会漏掉来回切换的错误，保存所有原文又会浪费内存。
复盘　首个错误后移是否说明已通过的行没有被改写？怎样保护原来正确的证据？
"""

from collections.abc import Callable

HOOK = "repair_audit_findings"
Feedback = tuple[str, int | None]
Rows = tuple[tuple[int, str], ...]
Parser = Callable[[str], tuple[str, int | None, Rows]]


def solve(generate: Callable[[Feedback | None], str], parse: Parser,
          retries: int) -> tuple[str, int, Rows]:
    raise NotImplementedError("TODO LAB-456")


def check():
    rows = ((2, "legacy"),)
    ok = ("ok", None, rows)
    syntax, root = ("syntax", None, ()), ("root", None, ())
    first, second = ("shape", 1, ()), ("shape", 2, ())
    status = ("status", 2, ())

    def run(script, retries, expected):
        events = []

        def generate(feedback):
            events.append(feedback)
            return f"样本{len(events)}"

        def parse(text):
            assert text == f"样本{len(events)}"
            events.append(text)
            return script[len(events) // 2 - 1]

        assert solve(generate, parse, retries) == expected
        assert events[::2] == [None] + [item[:2] for item in script[:-1]]
        assert len(events) == 2 * len(script)

    run([ok], 0, ("parsed", 1, rows))
    run([syntax], 0, ("exhausted", 1, ()))
    run([syntax, root, first, second, ok], 4, ("parsed", 5, rows))
    run([second, status, second], 2, ("cycle", 3, ()))
    run([syntax, syntax], 5, ("cycle", 2, ()))
    run([first, second, first], 2, ("regressed", 3, ()))
    run([status, root], 4, ("regressed", 2, ()))
    run([first, second], 1, ("exhausted", 2, ()))
    run([("ok", None, ())], 1, ("parsed", 1, ()))
    failure = RuntimeError("解析中断")
    calls = []

    def fail(text):
        calls.append(text)
        raise failure

    try:
        solve(lambda feedback: "原文", fail, 2)
    except RuntimeError as caught:
        assert caught is failure and calls == ["原文"]
    else:
        raise AssertionError("解析异常不得吞掉")
