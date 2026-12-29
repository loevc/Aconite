"""LAB-356 回执重复或乱序时，怎样将完整快照转成一次划账的增量？

current 是已登记状态，incoming 是同一请求的新快照。UsageRecord 中的
usage 来自 LAB-355，final 表示是否收到最终回执。两者的请求编号必须一致，
charged、held、released 都是非负整数（排除 bool），三项合计必须保持不变。
final 必须为 bool，最终记录不能有冻结额。先检查两份记录，非法抛 ValueError。

已计与已释放均不可撤销。若新快照的这两项都不小于旧值，则允许前进；
两项都不大于旧值的旧预估可忽略。若一升一降，或最终回执要求撤销已计或
已释放点数，抛 ValueError。两份最终记录必须一致。最终状态之后只接受
兼容的迟到预估（两项不超过最终值），不能退回预估状态。

返回 UsageUpdate(保留的记录, 本次新增计入点数, 本次新增释放点数)。
同值的最终回执可把预估升级为最终状态，即使增量为零。重复或过时的消息
保留 current，两个增量都为零。不访问外部账本，调用方负责原子保存。

提示：类比 Java 消息消费者处理累计计数，区分当前总值和本次变化。
复盘：如果保存记录和实际划账分两次提交，中途退出后会多计还是少计？
"""

from dataclasses import replace

from .token_stream import StreamUsage, UsageRecord, UsageUpdate

HOOK = "reconcile_usage"


def solve(current: UsageRecord, incoming: UsageRecord) -> UsageUpdate:
    raise NotImplementedError("TODO LAB-356")


def check():
    initial = UsageRecord("r", StreamUsage(0, 40, 0), False)
    partial = UsageRecord("r", StreamUsage(30, 10, 0), False)
    final = UsageRecord("r", StreamUsage(35, 0, 5), True)
    exact = replace(final, final=False)
    assert solve(initial, partial) == UsageUpdate(partial, 30, 0)
    assert solve(partial, final) == UsageUpdate(final, 5, 5)
    assert solve(initial, final) == UsageUpdate(final, 35, 5)
    assert solve(partial, exact) == UsageUpdate(exact, 5, 5)
    assert solve(exact, final) == UsageUpdate(final, 0, 0)
    for old, incoming in ((partial, partial), (partial, initial), (exact, partial),
                          (final, final), (final, exact), (final, initial)):
        assert solve(old, incoming) == UsageUpdate(old, 0, 0)

    def invalid(old, incoming):
        try:
            solve(old, incoming)
        except ValueError:
            return
        raise AssertionError("校验身份、点数守恒和状态冲突")

    invalid(final, replace(final, request="other"))
    invalid(final, replace(final, usage=StreamUsage(40, 0, 0)))
    invalid(partial, replace(final, usage=StreamUsage(25, 0, 15)))
    conflict = UsageRecord("r", StreamUsage(25, 5, 10), False)
    invalid(partial, conflict)
    invalid(conflict, partial)
    invalid(final, conflict)
    for bad in (replace(partial, final=True), replace(partial, final=0),
                replace(partial, usage=StreamUsage(30, 11, 0)),
                replace(partial, usage=StreamUsage(-1, 41, 0)),
                replace(partial, usage=StreamUsage(30, 10.0, 0)),
                replace(partial, usage=StreamUsage(30, 9, True))):
        invalid(initial, bad)
        invalid(bad, initial)
