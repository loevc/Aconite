"""LAB-303 更正、撤回和重复回执乱序到达，哪条才能作为诊断证据？

一次调用由唯一 attempt 和可信 Check 标识。opened、deadline 为非负整数，
排除 bool，且 opened < deadline，否则抛 ValueError。回执为无序元组。
信道已认证，arrived 是本地接收时刻，revision 是工具为本次调用分配的正整数。
回执字段格式合法，finding 为 None 表示该版撤回，其他取值均为 Finding。

1. 仅考虑 attempt、tool 名均相同且 opened <= arrived < deadline 的回执。
2. 在上述范围内只看最高 revision。无候选返回 None。相同版本允许重复投递，
   只比较 finding。最高版本存在不同内容（含撤回与正文并存）时返回字符串 conflict。
3. 唯一内容为撤回返回 None。否则其 trace 和 origin 必须与 check.target 完全相同，
   kind 必须是 timeout、drop、rule、pass 之一。违反任一条件返回 conflict，
   绝不回退到旧版。合法则返回实际 Finding，允许它与预期 kind 不同。

不改输入，目标时间 O(n)、额外空间 O(1)。提示：类比 Go 消费带版本号的事件，
先区分传输边界和内容校验。更高版本可能覆盖早先的冲突。
复盘：没有回执和收到 kind 为 timeout 的回执，对 LAB-302 来说有什么差别？
"""

from dataclasses import replace
from itertools import permutations

from .report_verdict import CORRECTED, FIRST, MIRROR, PROBE, WITHDRAWN, Check, EvidenceReply, Finding

HOOK = "reconcile_evidence"


def solve(attempt: str, check: Check, opened: int, deadline: int,
          replies: tuple[EvidenceReply, ...]) -> Finding | str | None:
    raise NotImplementedError("TODO LAB-303")


def check():
    def select(*batch):
        return solve("job-1", MIRROR, 10, 15, batch)

    assert select() is None
    assert select(replace(FIRST, arrived=10)) == FIRST.finding
    for foreign in (replace(CORRECTED, attempt="other"), replace(CORRECTED, tool="other"),
                    replace(CORRECTED, arrived=9), replace(CORRECTED, arrived=15)):
        assert select(foreign) is None
        assert select(FIRST, foreign) == FIRST.finding
    assert select(FIRST, WITHDRAWN, WITHDRAWN) is None
    assert select(CORRECTED, replace(CORRECTED, arrived=14)) == CORRECTED.finding
    assert select(CORRECTED, WITHDRAWN) == "conflict"
    assert select(CORRECTED, replace(CORRECTED, finding=FIRST.finding)) == "conflict"
    for change in (dict(trace="old"), dict(origin="other"), dict(kind="unknown")):
        bad = replace(CORRECTED, finding=replace(MIRROR.target, **change))
        assert select(FIRST, bad) == "conflict"
    newer = replace(FIRST, revision=9, finding=replace(MIRROR.target, kind="timeout"))
    for batch in permutations((FIRST, CORRECTED, WITHDRAWN, newer)):
        assert select(*batch) == newer.finding
    other = EvidenceReply("x", PROBE.name, 0, 4, PROBE.target)
    assert solve("x", PROBE, 0, 1, (other,)) == PROBE.target
    for start, end in ((True, 4), (0, True), (-1, 1), (0, 2.5), (4, 4), (5, 4)):
        try:
            solve("x", PROBE, start, end, ())
        except ValueError:
            continue
        raise AssertionError("无效接收窗口")
