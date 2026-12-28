"""LAB-274 追问之后，哪条用户回复可以恢复本次报告发送？

运行时已核实用户和会话。question 是待答问题编号，revision 是当前报告版本。
limits 不允许删减，offered 是已向用户展示的全文所需条数，大于当前上限。
reply 是结构化回复。先检查问题编号，不同返回 ignore。再检查报告版本，
不一致返回 refresh。这两种情况都不能继续使用回复里的选择。

匹配时，summary 仅打开本次删减许可，full 仅将条数上限调整到 offered。
这两个选择返回新的 Delivery，保持每条字节上限不变。cancel 返回 cancel，
unclear 返回 clarify。其他未定义的匹配选项抛 ValueError。不得修改长期偏好。

提示：像处理 Java 异步回调一样，先关联请求，再解释操作。可用 dataclasses.replace。
复盘：为何用户答应把旧版报告压缩后，不能直接对新增了诊断内容的新版沿用授权？
"""

from .localized_report import Delivery, Reply

HOOK = "resume_delivery"


def solve(question: str, revision: int, limits: Delivery, offered: int, reply: Reply) -> Delivery | str:
    raise NotImplementedError("TODO LAB-274")


def check():
    original = Delivery(88, 1, False)

    def decide(choice, question="x", revision=8):
        return solve("x", 8, original, 5, Reply(question, revision, choice))

    assert decide("summary") == Delivery(88, 1, True)
    assert decide("full") == Delivery(88, 5, False)
    assert decide("cancel") == "cancel"
    assert decide("unclear") == "clarify"
    assert decide("summary", "old", 7) == "ignore"
    assert decide("cancel", "old") == "ignore"
    assert decide("summary", revision=7) == "refresh"
    assert decide("full", revision=9) == "refresh"
    assert decide("unknown", "old") == "ignore"
    assert original == Delivery(88, 1, False)
    try:
        decide("unknown")
    except ValueError:
        return
    raise AssertionError("匹配的问题收到未知选项时必须拒绝")
